use base64::Engine;
use image::{ImageBuffer, ImageEncoder, RgbaImage};
use std::io::Cursor;

use crate::errors::{HelperError, Result};

#[derive(Clone)]
pub enum ImageFormat {
    Png,
    Jpeg,
}

impl ImageFormat {
    pub fn from_str(s: &str) -> Result<Self> {
        match s.to_lowercase().as_str() {
            "png" => Ok(ImageFormat::Png),
            "jpeg" | "jpg" => Ok(ImageFormat::Jpeg),
            _ => Err(HelperError::InvalidArgument(format!(
                "Unsupported image format: {}",
                s
            ))),
        }
    }

    pub fn mime_type(&self) -> &'static str {
        match self {
            ImageFormat::Png => "image/png",
            ImageFormat::Jpeg => "image/jpeg",
        }
    }
}

pub fn encode_image_to_base64(
    image_data: &[u8],
    width: u32,
    height: u32,
    format: ImageFormat,
    quality: Option<u8>,
) -> Result<String> {
    let rgba_image: RgbaImage = ImageBuffer::from_raw(width, height, image_data.to_vec())
        .ok_or_else(|| HelperError::Internal("Failed to create image from raw data".to_string()))?;

    let mut buffer = Cursor::new(Vec::new());

    match format {
        ImageFormat::Png => {
            let encoder = image::codecs::png::PngEncoder::new(&mut buffer);
            encoder.write_image(rgba_image.as_raw(), width, height, image::ColorType::Rgba8)?;
        }
        ImageFormat::Jpeg => {
            let rgb_image = rgba_to_rgb(&rgba_image);
            let quality = quality.unwrap_or(90).clamp(1, 100);
            let encoder = image::codecs::jpeg::JpegEncoder::new_with_quality(&mut buffer, quality);
            encoder.write_image(rgb_image.as_raw(), width, height, image::ColorType::Rgb8)?;
        }
    }

    let encoded = base64::engine::general_purpose::STANDARD.encode(buffer.into_inner());
    Ok(encoded)
}

fn rgba_to_rgb(rgba_image: &RgbaImage) -> image::ImageBuffer<image::Rgb<u8>, Vec<u8>> {
    let (width, height) = rgba_image.dimensions();
    let mut rgb_data = Vec::with_capacity((width * height * 3) as usize);

    for pixel in rgba_image.pixels() {
        rgb_data.push(pixel[0]); // R
        rgb_data.push(pixel[1]); // G
        rgb_data.push(pixel[2]); // B
    }

    image::ImageBuffer::from_raw(width, height, rgb_data)
        .expect("Failed to create RGB image from RGBA data")
}
