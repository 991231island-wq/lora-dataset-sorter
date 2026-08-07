import os
import shutil
import glob
import base64
from openai import OpenAI

# ModelScope Free API Token
MODELSCOPE_TOKEN = os.getenv("MODELSCOPE_API_TOKEN", "ms-148a3d8f-95e5-4262-ae3c-fde27ac6cc6c")

client = OpenAI(
    base_url="https://api-inference.modelscope.cn/v1/",
    api_key=MODELSCOPE_TOKEN
)

def encode_image(image_path):
    """Encode local image to base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def classify_image(image_path, categories):
    """Classify image using Qwen2.5-VL via ModelScope API."""
    base64_image = encode_image(image_path)
    categories_str = ", ".join(categories)
    
    prompt = f"""Analyze this image and classify it strictly into ONE of these categories: [{categories_str}].
Return ONLY the category name without any formatting or punctuation.
If the image is severely distorted or corrupted, return 'bad_quality'."""

    try:
        response = client.chat.completions.create(
            model="Qwen/Qwen2.5-VL-72B-Instruct",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
                        {"type": "text", "text": prompt}
                    ]
                }
            ]
        )
        
        result = response.choices[0].message.content.strip()
        print(f"Image {os.path.basename(image_path)} -> Classified as: [{result}]")
        
        for category in categories + ['bad_quality']:
            if category.lower() in result.lower():
                return category
        return "others"
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return "others"

def process_dataset(source_folder, categories):
    """Process all images in source folder and sort them."""
    valid_exts = ('*.jpg', '*.jpeg', '*.png', '*.webp')
    image_paths = []
    for ext in valid_exts:
        image_paths.extend(glob.glob(os.path.join(source_folder, ext)))

    if not image_paths:
        print(f"No images found in {source_folder}")
        return

    print(f"Found {len(image_paths)} images. Starting classification...")

    for cat in categories + ['bad_quality', 'others']:
        os.makedirs(os.path.join(source_folder, cat), exist_ok=True)

    for img_path in image_paths:
        category = classify_image(img_path, categories)
        target_dir = os.path.join(source_folder, category)
        shutil.move(img_path, os.path.join(target_dir, os.path.basename(img_path)))

if __name__ == "__main__":
    SOURCE_DIR = r"./raw_images"
    MY_CATEGORIES = ["full_body", "half_body", "close_up"]
    process_dataset(SOURCE_DIR, MY_CATEGORIES)
