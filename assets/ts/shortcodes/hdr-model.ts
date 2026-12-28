import * as THREE from "three/src/Three.js"
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js"
import type {
    GLTF,
    GLTFReference,
} from "three/examples/jsm/loaders/GLTFLoader.js"
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js"
import WebGPURenderer from "three/src/renderers/webgpu/WebGPURenderer.js"
import {
    checkDynamicRangeHigh,
    checkHDRCanvas,
    checkWebGPUHDRCanvas,
    loadUltraHDRImageFromBytes,
} from "@projektemacher/hdr-canvas"

declare global {
    interface HTMLCanvasElement {
        scene?: THREE.Scene
        renderer?: THREE.WebGLRenderer | WebGPURenderer
    }
}

let scene: THREE.Scene
let renderer: THREE.WebGLRenderer | WebGPURenderer
let camera: THREE.PerspectiveCamera
let controls: OrbitControls
let model: THREE.Object3D | undefined

/** Subset of the glTF JSON needed for texture extraction and mapping. */
interface GlbJsonLike {
    images?: {
        mimeType?: string
        uri?: string
        bufferView?: number
        name?: string
    }[]
    bufferViews?: { byteOffset?: number; byteLength?: number }[]
    textures?: { source?: number }[]
}

/** Raw image data extracted from a GLB container. */
interface GlbImageData {
    index: number
    mimeType: string | undefined
    bytes: Uint8Array
}

const GLB_MAGIC = 0x46546c67
const CHUNK_JSON = 0x4e4f534a
const CHUNK_BIN = 0x004e4942

/** Splits a GLB container into its glTF JSON and binary chunk. */
function parseGlb(buffer: ArrayBuffer): {
    json: GlbJsonLike
    bin: DataView | undefined
} {
    const view = new DataView(buffer)
    if (buffer.byteLength < 20 || view.getUint32(0, true) !== GLB_MAGIC) {
        throw new Error("Not a GLB container")
    }
    let offset = 12
    let json: GlbJsonLike | undefined
    let bin: DataView | undefined
    while (offset + 8 <= buffer.byteLength) {
        const length = view.getUint32(offset, true)
        const type = view.getUint32(offset + 4, true)
        if (type === CHUNK_JSON) {
            json = JSON.parse(
                new TextDecoder().decode(
                    new Uint8Array(buffer, offset + 8, length)
                )
            )
        } else if (type === CHUNK_BIN) {
            bin = new DataView(buffer, offset + 8, length)
        }
        offset += 8 + length
    }
    if (json === undefined) {
        throw new Error("GLB container is missing its JSON chunk")
    }
    return { json, bin }
}

/** Extracts the image data of all glTF images from a GLB buffer. */
async function extractGlbImages(
    buffer: ArrayBuffer,
    modelUrl: URL
): Promise<GlbImageData[]> {
    const { json, bin } = parseGlb(buffer)
    const result: GlbImageData[] = []
    const images = json.images ?? []
    for (let index = 0; index < images.length; index++) {
        const image = images[index]
        let bytes: Uint8Array | undefined
        if (image.bufferView !== undefined) {
            const view = json.bufferViews?.[image.bufferView]
            const byteOffset = view?.byteOffset ?? 0
            const byteLength = view?.byteLength ?? 0
            if (
                bin !== undefined &&
                byteOffset + byteLength <= bin.byteLength
            ) {
                bytes = new Uint8Array(
                    bin.buffer,
                    bin.byteOffset + byteOffset,
                    byteLength
                )
            }
        } else if (image.uri !== undefined) {
            const response = await fetch(new URL(image.uri, modelUrl))
            if (response.ok) {
                bytes = new Uint8Array(await response.arrayBuffer())
            }
        }
        if (bytes !== undefined) {
            result.push({ index, mimeType: image.mimeType, bytes })
        }
    }
    return result
}

/** Half float DataTexture from a decoded HDR image with linear values. */
function createHDRDataTexture(image: {
    data: Float16Array
    width: number
    height: number
}): THREE.DataTexture {
    const data = new Uint16Array(
        image.data.buffer,
        image.data.byteOffset,
        image.data.length
    )
    const texture = new THREE.DataTexture(
        data,
        image.width,
        image.height,
        THREE.RGBAFormat,
        THREE.HalfFloatType
    )
    texture.colorSpace = THREE.LinearSRGBColorSpace
    texture.minFilter = THREE.LinearFilter
    texture.magFilter = THREE.LinearFilter
    texture.generateMipmaps = true
    texture.flipY = false
    texture.needsUpdate = true
    return texture
}

/** Resolves the glTF image index a three.js texture was loaded from. */
function resolveImageIndex(gltf: GLTF, map: THREE.Texture): number | undefined {
    const association = gltf.parser.associations.get(map) as
        GLTFReference | GLTFReference[] | undefined
    const reference = Array.isArray(association) ? association[0] : association
    const textureIndex = reference?.textures
    if (typeof textureIndex !== "number") {
        return undefined
    }
    const source = gltf.parser.json.textures?.[textureIndex]?.source
    return typeof source === "number" ? source : undefined
}

type TexturedMaterial = THREE.Material & {
    map?: THREE.Texture | null
    needsUpdate: boolean
}

/**
 * Replaces the base color textures of a loaded GLTF model with their UltraHDR
 * versions (gain map applied in JavaScript, since browsers do not apply gain
 * maps on texture uploads). Images without gain map metadata are left with
 * their original SDR texture.
 */
async function applyUltraHDRTextures(gltf: GLTF, modelUrl: URL): Promise<void> {
    const response = await fetch(modelUrl)
    if (!response.ok) {
        return
    }
    const images = await extractGlbImages(
        await response.arrayBuffer(),
        modelUrl
    )
    const byIndex = new Map(images.map((image) => [image.index, image]))
    const fallbackIndex = images.length === 1 ? images[0].index : undefined
    const usages: {
        material: TexturedMaterial
        map: THREE.Texture
        imageIndex: number | undefined
    }[] = []
    const totalUsages = new Map<THREE.Texture, number>()
    gltf.scene.traverse((object) => {
        const mesh = object as THREE.Mesh
        if (
            !mesh.isMesh ||
            mesh.material === undefined ||
            mesh.material === null
        ) {
            return
        }
        const materials = Array.isArray(mesh.material)
            ? mesh.material
            : [mesh.material]
        for (const source of materials) {
            const material = source as TexturedMaterial
            const map = material.map
            if (map === undefined || map === null) {
                continue
            }
            usages.push({
                material,
                map,
                imageIndex: resolveImageIndex(gltf, map) ?? fallbackIndex,
            })
            totalUsages.set(map, (totalUsages.get(map) ?? 0) + 1)
        }
    })

    const replaced = new Map<number, THREE.DataTexture>()
    for (const { imageIndex } of usages) {
        if (
            imageIndex === undefined ||
            replaced.has(imageIndex) ||
            !byIndex.has(imageIndex)
        ) {
            continue
        }
        const image = byIndex.get(imageIndex)!
        if (image.mimeType !== undefined && image.mimeType !== "image/jpeg") {
            continue
        }
        const decoded = await loadUltraHDRImageFromBytes(image.bytes, {
            colorSpace: "linear-srgb",
        })
        if (decoded === undefined) {
            continue
        }
        replaced.set(imageIndex, createHDRDataTexture(decoded))
    }

    const replacedMaps = new Map<THREE.Texture, number>()
    for (const { material, map, imageIndex } of usages) {
        const texture =
            imageIndex !== undefined ? replaced.get(imageIndex) : undefined
        if (texture === undefined) {
            continue
        }
        material.map = texture
        material.needsUpdate = true
        replacedMaps.set(map, (replacedMaps.get(map) ?? 0) + 1)
    }
    for (const [map, count] of totalUsages) {
        if (replacedMaps.get(map) === count) {
            map.dispose()
        }
    }
}

export function initModel(
    canvas: HTMLCanvasElement | null,
    modelUrl: string,
    _replacements?: unknown
): void {
    if (canvas === null) {
        console.log("Model canvas is null!")
        return
    }

    // True HDR requires the WebGPU canvas to actually accept rgba16float with
    // extended tone mapping (Safari ignores the format, WebKit bug 333331) on an
    // HDR-capable display/canvas. Without it the HDR texture would render
    // clipped through an SDR output, so the original SDR texture is kept.
    const hdrCapablePromise = (async (): Promise<boolean> =>
        (await checkWebGPUHDRCanvas()) &&
        (checkHDRCanvas() || checkDynamicRangeHigh()))()

    const loader = new GLTFLoader()
    scene = new THREE.Scene()
    canvas.scene = scene

    loader.load(
        modelUrl,
        function (gltf) {
            model = gltf.scene
            model.traverse((element) => {
                const material = (element as THREE.Mesh).material as
                    THREE.Material | THREE.Material[] | undefined
                if (
                    material !== undefined &&
                    !Array.isArray(material) &&
                    material.type !== undefined
                ) {
                    const targetMaterial = new THREE.MeshBasicMaterial()
                    THREE.MeshBasicMaterial.prototype.copy.call(
                        targetMaterial,
                        material
                    )
                    ;(element as THREE.Mesh).material = targetMaterial
                }
            })
            model.position.y = -1.0
            scene.add(model)
            void (async () => {
                if (!(await hdrCapablePromise)) {
                    return
                }
                await applyUltraHDRTextures(
                    gltf,
                    new URL(modelUrl, window.location.href)
                )
            })().catch((error) =>
                console.error("Failed to apply UltraHDR textures", error)
            )
        },
        function (_xhr) {
            //console.log( ( _xhr.loaded / _xhr.total * 100 ) + '% loaded' );
        },
        function (error) {
            console.log("An error happened", error)
        }
    )

    void (async () => {
        const hdrCapable = await hdrCapablePromise
        if (hdrCapable) {
            // Stock three delivers an HDR canvas (float16 + extended tone mapping) via `outputType`.
            renderer = new WebGPURenderer({
                canvas: canvas,
                antialias: true,
                outputType: THREE.HalfFloatType,
            })
            renderer.toneMapping = THREE.NoToneMapping
        } else {
            renderer = new THREE.WebGLRenderer({
                canvas: canvas,
                antialias: true,
            })
        }
        const parentWidth = (renderer.domElement.parentNode as HTMLElement)
            .clientWidth
        const parentHeight = (renderer.domElement.parentNode as HTMLElement)
            .clientHeight

        camera = new THREE.PerspectiveCamera(
            40,
            parentWidth / parentHeight,
            0.25,
            20
        )

        camera.position.set(0, 6, 10)
        camera.lookAt(0, 0, 0)

        const ratio = window.devicePixelRatio || 1
        renderer.setPixelRatio(ratio)

        renderer.setSize(parentWidth, parentHeight)
        renderer.setAnimationLoop(animate)
        renderer.setClearColor(0x000000, 0)
        controls = new OrbitControls(camera, renderer.domElement)
        controls.autoRotate = true
        controls.autoRotateSpeed = 0.05
        controls.minPolarAngle = 0
        controls.maxPolarAngle = Math.PI * 0.5
        controls.maxDistance = 18
        controls.minDistance = 4

        window.addEventListener("resize", () => {
            const parent = canvas.parentNode as HTMLElement
            camera.aspect = parent.clientWidth / parent.clientHeight
            camera.updateProjectionMatrix()
            renderer.setSize(parent.clientWidth, parent.clientHeight)
        })

        // Exposed for the print pipeline's window.__vivResize hook
        // (hdr-model.pdf-article.html): the renderer reference is needed to
        // upscale the canvas backing store before print-to-PDF.
        canvas.renderer = renderer
    })().catch((error) => console.error("Failed to initialize renderer", error))
}

function animate(): void {
    setTimeout(function () {
        requestAnimationFrame(animate)
    }, 1000 / 30)
    //requestAnimationFrame(animate);

    // required if controls.enableDamping or controls.autoRotate are set to true
    controls.update()
    renderer.render(scene, camera)
}

window.initModel = initModel
