import torch
from transformers import AutoImageProcessor, AutoModel, CLIPModel, CLIPProcessor

MODELS = {
    "clip": "openai/clip-vit-base-patch32",
    "dino": "facebook/dinov2-base",
    "dinocut": "facebook/dinov2-base",
}


class Embedder:
    def __init__(self, kind: str = "clip"):
        self.kind = kind
        name = MODELS[kind]
        if kind == "clip":
            self.model = CLIPModel.from_pretrained(name).eval()
            self.processor = CLIPProcessor.from_pretrained(name)
        else:
            self.model = AutoModel.from_pretrained(name).eval()
            self.processor = AutoImageProcessor.from_pretrained(name)

    @torch.no_grad()
    def embed(self, images):
        """images: список PIL-картинок -> массив нормированных векторов."""
        inputs = self.processor(images=images, return_tensors="pt")
        if self.kind == "clip":
            feats = self.model.get_image_features(pixel_values=inputs["pixel_values"])
            if not isinstance(feats, torch.Tensor):  # на случай другой версии библиотеки
                feats = feats.pooler_output
        else:
            feats = self.model(**inputs).last_hidden_state[:, 0]  # CLS-токен
        feats = torch.nn.functional.normalize(feats, dim=-1)
        return feats.cpu().numpy()