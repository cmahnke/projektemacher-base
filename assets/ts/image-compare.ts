import 'img-comparison-slider';

/* Opt-in opacity mode (opacity2 param): the range slider crossfades the
   second image over the first. Default clip blocks have no
   [data-image-compare-opacity] container and are unaffected. */
function initImageCompareOpacity(): void {
  document.querySelectorAll<HTMLElement>("[data-image-compare-opacity]").forEach((container) => {
    const slider = container.querySelector<HTMLInputElement>("input.image-compare-opacity-slider");
    const overlay = container.querySelector<HTMLImageElement>(".second img");
    if (slider === null || overlay === null) {
      return;
    }
    const apply = (): void => {
      overlay.style.opacity = slider.value;
    };
    slider.addEventListener("input", apply);
    apply();
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initImageCompareOpacity);
} else {
  initImageCompareOpacity();
}
