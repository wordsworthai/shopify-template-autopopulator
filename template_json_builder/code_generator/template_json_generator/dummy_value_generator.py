from template_json_builder.models.schema_and_code import element_level_properties
import random

_SAMPLE_URLS = [
    "https://example.com/",
    "https://example.org/",
]

_SAMPLE_COLORS = [
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A", "#98D8C8", 
    "#6C5CE7", "#FD79A8", "#FDCB6E", "#181818", "#ffffff", "#2d2d2d",
    "#FF5733", "#33FF57", "#5733FF", "#F1C40F", "#1ABC9C", "#E74C3C"
]

_SAMPLE_IMAGES = [
    "shopify://shop_images/Rectangle_665_cb55481e-53a8-4647-8754-ce9e5e38b98b.png",
    "shopify://shop_images/Rectangle_665.png",
    "shopify://shop_images/rob_image_copy.png",
    "shopify://shop_images/Mask_group_1_89d3664a-245d-4226-b92c-d85d1c46736b.png",
    "shopify://shop_images/a4f2054dc0ec13caa5e801ee9ad4d210_deb4ad28-643b-4523-8368-59a535a6e145.jpg"
]

_IMAGE_OBJECT_MAPPING = {
    "shopify://shop_images/Rectangle_665_cb55481e-53a8-4647-8754-ce9e5e38b98b.png" : {
        "id": "gid://shopify/ImageSource/46143113888061",
        "width": 499,
        "height": 289,
        "src": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/Rectangle_665_cb55481e-53a8-4647-8754-ce9e5e38b98b.png?v=1756465769"
    },
    "shopify://shop_images/Rectangle_665.png" : {
        "id": "gid://shopify/ImageSource/44772252025149",
        "width": 385,
        "height": 616,
        "src": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/Rectangle_665.png?v=1748924515"
    },
    "shopify://shop_images/rob_image_copy.png" : {
        "id": "gid://shopify/ImageSource/46143120703805",
        "width": 147,
        "height": 147,
        "src": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/rob_image_copy.png?v=1756465821"
    },
    "shopify://shop_images/Mask_group_1_89d3664a-245d-4226-b92c-d85d1c46736b.png" : {
        "id": "gid://shopify/ImageSource/46143124832573",
        "width": 147,
        "height": 147,
        "src": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/Mask_group_1_89d3664a-245d-4226-b92c-d85d1c46736b.png?v=1756465849"
    },
    "shopify://shop_images/a4f2054dc0ec13caa5e801ee9ad4d210_deb4ad28-643b-4523-8368-59a535a6e145.jpg": {
        "id": "gid://shopify/ImageSource/46143131812157",
        "width": 1080,
        "height": 1080,
        "src": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/a4f2054dc0ec13caa5e801ee9ad4d210_deb4ad28-643b-4523-8368-59a535a6e145.jpg?v=1756465909"
    }
}

_SAMPLE_VIDEOS = [
    "shopify://files/videos/860412f56fb5e78398db0170bacf7882d68aec57.mp4",
    "shopify://files/videos/2d4e71f6ea2e1aa3af106335340a5bbd7e39509c.mp4",
    "shopify://files/videos/8843ae24f658a82ed263e48ef701608ff1b7bd6d.mp4"
]

_VIDEO_OBJECT_MAPPING = {
   "shopify://files/videos/860412f56fb5e78398db0170bacf7882d68aec57.mp4" : {
        "filename": "860412f56fb5e78398db0170bacf7882d68aec57.mp4",
        "alt": "",
        "aspect_ratio": 0.5625,
        "id": "gid://shopify/Video/46088826257725",
        "preview_image" : {
            "id": "gid://shopify/ImageSource/46143135809853",
            "width": 540,
            "height": 960,
            "url": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/preview_images/15918c6ec2124476a705821bc3a52ab2.thumbnail.0000000000.jpg?v=1756465975"
        },
        "sources": [
            {
                "url": "https://cdn.shopify.com/videos/c/vp/15918c6ec2124476a705821bc3a52ab2/15918c6ec2124476a705821bc3a52ab2.HD-720p-1.6Mbps-56428454.mp4",
                "width": 404,
                "height": 720,
                "format": "mp4",
                "mimeType": "video/mp4"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/15918c6ec2124476a705821bc3a52ab2/15918c6ec2124476a705821bc3a52ab2.m3u8",
                "width": 404,
                "height": 720,
                "format": "m3u8",
                "mimeType": "application/x-mpegURL"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/15918c6ec2124476a705821bc3a52ab2/15918c6ec2124476a705821bc3a52ab2.SD-480p-0.9Mbps-56428454.mp4",
                "width": 270,
                "height": 480,
                "format": "mp4",
                "mimeType": "video/mp4"
            }
        ]
    },
    "shopify://files/videos/2d4e71f6ea2e1aa3af106335340a5bbd7e39509c.mp4" : {
        "filename": "2d4e71f6ea2e1aa3af106335340a5bbd7e39509c.mp4",
        "alt": "",
        "aspect_ratio": 0.5625,
        "id": "gid://shopify/Video/42847152767293",
        "preview_image": {
            "id": "gid://shopify/ImageSource/42873399083325",
            "width": 720,
            "height": 1280,
            "url": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/preview_images/5364d642e17f47769e4fe604f1cc6569.thumbnail.0000000000.jpg?v=1738227786"
        },
        "sources": [
            {
                "url": "https://cdn.shopify.com/videos/c/vp/5364d642e17f47769e4fe604f1cc6569/5364d642e17f47769e4fe604f1cc6569.HD-1080p-2.5Mbps-41802848.mp4",
                "width": 606,
                "height": 1080,
                "format": "mp4",
                "mimeType": "video/mp4"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/5364d642e17f47769e4fe604f1cc6569/5364d642e17f47769e4fe604f1cc6569.m3u8",
                "width": 606,
                "height": 1080,
                "format": "m3u8",
                "mimeType": "application/x-mpegURL"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/5364d642e17f47769e4fe604f1cc6569/5364d642e17f47769e4fe604f1cc6569.HD-720p-1.6Mbps-41802848.mp4",
                "width": 404,
                "height": 720,
                "format": "mp4",
                "mimeType": "video/mp4"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/5364d642e17f47769e4fe604f1cc6569/5364d642e17f47769e4fe604f1cc6569.SD-480p-0.9Mbps-41802848.mp4",
                "width": 270,
                "height": 480,
                "format": "mp4",
                "mimeType": "video/mp4"
            }
        ]
    },
    "shopify://files/videos/8843ae24f658a82ed263e48ef701608ff1b7bd6d.mp4" : {
        "filename": "8843ae24f658a82ed263e48ef701608ff1b7bd6d.mp4",
        "alt": "",
        "aspect_ratio": 0.5625,
        "id": "gid://shopify/Video/46088832745789",
        "preview_image" : {
            "id": "gid://shopify/ImageSource/46143142297917",
            "width": 720,
            "height": 1280,
            "url": "https://cdn.shopify.com/s/files/1/0000/0000/0000/files/preview_images/f1479def6e19481da800236e05d9695f.thumbnail.0000000000.jpg?v=1756466019"
        },
        "sources": [
            {
                "url": "https://cdn.shopify.com/videos/c/vp/f1479def6e19481da800236e05d9695f/f1479def6e19481da800236e05d9695f.HD-1080p-2.5Mbps-56428488.mp4",
                "width": 606,
                "height": 1080,
                "format": "mp4",
                "mimeType": "video/mp4"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/f1479def6e19481da800236e05d9695f/f1479def6e19481da800236e05d9695f.m3u8",
                "width": 606,
                "height": 1080,
                "format": "m3u8",
                "mimeType": "application/x-mpegURL"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/f1479def6e19481da800236e05d9695f/f1479def6e19481da800236e05d9695f.HD-720p-1.6Mbps-56428488.mp4",
                "width": 404,
                "height": 720,
                "format": "mp4",
                "mimeType": "video/mp4"
            },
            {
                "url": "https://cdn.shopify.com/videos/c/vp/f1479def6e19481da800236e05d9695f/f1479def6e19481da800236e05d9695f.SD-480p-0.9Mbps-56428488.mp4",
                "width": 270,
                "height": 480,
                "format": "mp4",
                "mimeType": "video/mp4"
            }
        ]
    }
}

_SAMPLE_SENTENCES = [
    "Welcome to our store!",
    "Discover our latest collection of products.",
    "Enjoy exclusive discounts this season.",
    "Check out our blog for tips and inspiration.",
    "Thank you for visiting! We value your feedback.",
    "Shop now and experience quality like never before.",
    "Explore our new arrivals and find your favorites.",
    "Stay updated with our newsletter for the latest trends.",
    "Our products are crafted with care and precision.",
    "Join our community and share your experiences with us."
]

_SAMPLE_SHORT_PHRASES = [
    "Sale now on!",
    "Top quality.",
    "Shop today!",
    "Limited offer.",
    "Best prices."
]

def generate_random_richtext():
    return "<p>" + random.choice(_SAMPLE_SENTENCES) + "</p>"


def generate_random_range(metadata):
    min_value = metadata.get("min", 0.0)
    max_value = metadata.get("max", 100.0)
    step = metadata.get("step", 1.0)
    possible_values = [
        round(min_value + i * step, 10)
        for i in range(int((max_value - min_value) / step) + 1)
    ]
    return random.choice(possible_values)


def generate_random_color():
    return random.choice(_SAMPLE_COLORS)


def generate_random_select(options_metadata):
    options_without_none = [option for option in options_metadata if option != 'none']
    return random.choice(options_without_none) if options_metadata else None


def generate_random_url():
    return random.choice(_SAMPLE_URLS)


def generate_random_text(helper, property_field_name):
    if property_field_name.endswith('width'):
        return f"{random.randint(10, 100)}px"
    elif helper is None:
        return random.choice(_SAMPLE_SHORT_PHRASES)
    elif helper in [element_level_properties.PropertyValueHelperFieldType.WIDTH.value, element_level_properties.PropertyValueHelperFieldType.MAX_WIDTH.value]:
        return f"{random.randint(10, 100)}px"
    elif helper == element_level_properties.PropertyValueHelperFieldType.HEIGHT.value:
        return f"{random.randint(10, 500)}px"
    elif helper == element_level_properties.PropertyValueHelperFieldType.LETTER_SPACE.value:
        return f"{round(random.uniform(0.0, 5.0), 2)}px"
    elif helper == element_level_properties.PropertyValueHelperFieldType.PADDING_DIM.value:
        return f"{random.randint(1, 60)}%"
    else:
        raise ValueError("Undefined PropertyValueHelperFieldType: {0}".format(helper))
        

def generate_random_image_picker():
    image_key = random.choice(_SAMPLE_IMAGES)
    return _IMAGE_OBJECT_MAPPING[image_key]

def generate_random_video():
    video_key = random.choice(_SAMPLE_VIDEOS)
    return _VIDEO_OBJECT_MAPPING[video_key]

def generate_random_checkbox():
    return random.choice([True, False])


def generate_random_property_field_value(
    element_type: str,
    element_property_info: element_level_properties.ElementPropertyInfo
):
    field_type = element_property_info.shopify_schema_info.shopify_schema_field_type
    metadata = element_property_info.shopify_schema_info.shopify_schema_field_metadata
    helper = element_property_info.autopopulation_info.property_value_helper if element_property_info.autopopulation_info else None

    if field_type == element_level_properties.ShopifySchemaFieldType.RICHTEXT.value:
        return generate_random_richtext()
    elif field_type == element_level_properties.ShopifySchemaFieldType.RANGE.value:
        return generate_random_range(metadata)
    elif field_type == element_level_properties.ShopifySchemaFieldType.COLOR.value:
        return generate_random_color()
    elif field_type == element_level_properties.ShopifySchemaFieldType.SELECT.value:
        return generate_random_select(metadata)
    elif field_type == element_level_properties.ShopifySchemaFieldType.COLOR_BACKGROUND.value:
        return generate_random_color()
    elif field_type == element_level_properties.ShopifySchemaFieldType.CHECKBOX.value:
        return generate_random_checkbox()
    elif field_type == element_level_properties.ShopifySchemaFieldType.IMAGE_PICKER.value:
        return generate_random_image_picker()
    elif field_type == element_level_properties.ShopifySchemaFieldType.TEXT.value:
        text = generate_random_text(helper, element_property_info.property_field_name)
        if element_type == "icon" or element_type == "star":
            return "star.svg"
        else:
            return text
    elif field_type == element_level_properties.ShopifySchemaFieldType.URL.value:
        return generate_random_url()
    elif field_type in [element_level_properties.ShopifySchemaFieldType.PRODUCT.value, element_level_properties.ShopifySchemaFieldType.HTML.value]:
        return ""  # Placeholder for specific logic if needed
    elif field_type in [element_level_properties.ShopifySchemaFieldType.VIDEO.value]:
        return generate_random_video()
    else:
        raise ValueError("Undefined shopify schema type.")