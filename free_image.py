import io, os
from PIL import Image, ImageOps, ImageChops, ImageStat

_PIPE = None

def generate(reference, outfit, scene, seed):
    global _PIPE
    import torch
    from diffusers import StableDiffusionInstructPix2PixPipeline, EulerAncestralDiscreteScheduler
    torch.set_num_threads(min(4, os.cpu_count() or 2))
    original = ImageOps.fit(Image.open(reference).convert("RGB"), (384, 512))
    if _PIPE is None:
        pipe = StableDiffusionInstructPix2PixPipeline.from_pretrained("timbrooks/instruct-pix2pix", torch_dtype=torch.float32, use_safetensors=True)
        pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
        pipe.enable_attention_slicing()
        pipe.to("cpu")
        _PIPE = pipe
    pipe = _PIPE
    prompt = f"Change the clothing to {outfit} and the background to {scene}. Keep the same adult woman's face, hair, natural photographic appearance and facial features. No lettering."
    result = pipe(prompt, image=original, num_inference_steps=16, image_guidance_scale=1.7, guidance_scale=7, generator=torch.Generator(device="cpu").manual_seed(seed))
    if result.nsfw_content_detected and result.nsfw_content_detected[0]:
        raise RuntimeError("Image safety check failed")
    edited = result.images[0].convert("RGB")
    if sum(ImageStat.Stat(ImageChops.difference(original, edited)).mean)/3 < 5:
        raise RuntimeError("Image edit too similar to reference")
    buffer = io.BytesIO()
    edited.save(buffer, format="JPEG", quality=94)
    return buffer.getvalue()
