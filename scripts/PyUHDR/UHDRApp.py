import os
import shutil
import logging
import subprocess
import atexit
import tempfile

from PIL import Image
import cv2 as cv
import numpy as np

docker_image = "ghcr.io/cmahnke/hdr-tools:imagemagick-7.1.1-36-uhdr-main-ffmpeg"
default_ultrahdr_app_bin = "ultrahdr_app"
default_ultrahdr_app_path = f"/usr/local/bin/{default_ultrahdr_app_bin}"


class UHDRApp:
    def __init__(self, debug=False, docker=None, docker_client=None):
        """Select how ``ultrahdr_app`` is executed.

        ``docker=None`` (default) auto-detects: a local ``ultrahdr_app``
        binary (``/usr/local/bin/ultrahdr_app`` or on ``PATH``) is used
        directly, without Docker; only when no local binary is found is
        Docker tried. ``docker=False`` forces the local binary,
        ``docker=True`` forces Docker. A passed ``docker_client`` selects
        Docker with that client.
        """
        self.debug = debug
        self.ultrahdr_app_path = UHDRApp._find_binary()
        self.client = None
        if docker_client is not None:
            self.client = docker_client
        elif docker is True or (docker is None and self.ultrahdr_app_path is None):
            self.client = UHDRApp.init_docker()
            if self.client is None and docker is True:
                raise RuntimeError(
                    "Docker was requested explicitly, but no Docker client could be initialized "
                    "(is the daemon running and the 'docker' python package installed?)"
                )
        if self.client is not None:
            logging.warning(f"UltraHDR app initialized, Docker mode (local binary: {self.ultrahdr_app_path})")
        elif self.ultrahdr_app_path is not None:
            logging.warning(f"UltraHDR app initialized, binary is at {self.ultrahdr_app_path} (local mode, no Docker)")
        else:
            msg = (
                f"UltraHDR app binary '{default_ultrahdr_app_bin}' not found in PATH or at {default_ultrahdr_app_path} "
                "and Docker is not available either. Install libultrahdr (e.g. 'brew install libultrahdr' on macOS, "
                "see scripts/PyUHDR/README.md) or start a Docker daemon."
            )
            logging.error(msg)
            raise FileNotFoundError(msg)

    @staticmethod
    def _find_binary():
        if os.path.isfile(default_ultrahdr_app_path) and os.access(default_ultrahdr_app_path, os.X_OK):
            return default_ultrahdr_app_path
        return shutil.which(default_ultrahdr_app_bin)

    def uhdr_process(self, image, gainmap_file, out_file="out.jpeg"):
        if isinstance(image, str):
            with Image.open(image) as img:
                width, height = img.size
            logging.info(f"Loaded file {image}, dimensions {width}x{height}")
        elif isinstance(image, Image.Image):
            logging.warning(f"PIL Image passed to UHDR app wrapper, saving as file - metadata might get lost!")
            width, height = image.size
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".jpg", delete=False, dir=os.getcwd()) as sdr:
                logging.info(f"Saving PIL Image to {sdr.name}")
                image.save(sdr)
                image = sdr.name
            if not self.debug:
                atexit.register(os.remove, image)
            else:
                logging.info(f"Debug enabled, keeping file {image} after end of program")

        elif isinstance(image, (np.ndarray, np.generic)):
            logging.warning(
                f"NumPy Array (certainly from OpenCV) passed to UHDR app wrapper, saving as file - metadata might get lost!"
            )
            height, width, channels = image.shape
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".jpg", delete=False, dir=os.getcwd()) as sdr:
                logging.info(f"Saving NumPy Image to {sdr.name}")
                cv.imwrite(sdr.name, image)
                image = sdr.name
            if not self.debug:
                atexit.register(os.remove, image)
            else:
                logging.info(f"Debug enabled, keeping file {image} after end of program")

        else:
            logging.error(f"Can't handle image of type {type(image)}")
            raise ValueError(f"Unknown type {type(image)}")

        logging.info(
            f"Starting processing of input file {image} with gainmap {gainmap_file}, dimensions {width}x{height} to {out_file}"
        )
        if self.client is None:
            return self.uhdr_process_cli(image, gainmap_file, width, height, out_file)
        else:
            return self.uhdr_process_docker(image, gainmap_file, width, height, out_file)

    def uhdr_process_cli(self, input, gainmap_file, width, height, out_file="out.jpeg"):
        args = [
            self.ultrahdr_app_path,
            "-m",
            "0",
            "-p",
            gainmap_file,
            "-i",
            input,
            "-w",
            str(width),
            "-h",
            str(height),
            "-a",
            "0",
            "-z",
            out_file,
        ]
        logging.debug(f"$ {' '.join(args)}")
        subprocess.check_call(args)
        return out_file

    def uhdr_process_docker(self, input_file, gainmap_file, width, height, out_file="out.jpeg"):
        args = [
            default_ultrahdr_app_bin,
            "-m",
            "0",
            "-p",
            gainmap_file,
            "-i",
            input_file,
            "-w",
            str(width),
            "-h",
            str(height),
            "-a",
            "0",
            "-z",
            out_file,
        ]
        logging.debug(f"$ DOCKER {' '.join(args)}")
        self.client.containers.run(
            docker_image,
            args,
            volumes=[f"{os.getcwd()}:{os.getcwd()}"],
            working_dir=os.getcwd(),
        )
        return out_file

    @staticmethod
    def init_docker():
        # Imported lazily so that local (CLI) mode works without the
        # 'docker' python package and without a running daemon.
        import docker

        client = None
        try:
            client = docker.from_env()
            image = docker_image.split("/")
            repo = image.pop(0)
            image = "/".join(image)
            image = image.split(":")
            tag = image.pop(-1)
            logging.warning(f"Pulling {image[0]}, tag {tag} from {repo}")
            local_images =  client.images.list(filters={"reference": f"{repo}/{image[0]}"})
            if len(local_images) < 1:
                client.images.pull(f"{repo}/{image[0]}", tag=tag)
        except Exception as e:
            logging.warning(f"Couldn't connect to docker: {e}")
        return client
