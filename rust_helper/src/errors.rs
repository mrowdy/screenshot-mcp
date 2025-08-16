use serde::{Deserialize, Serialize};
use thiserror::Error;

#[derive(Debug, Error, Serialize, Deserialize, Clone)]
#[serde(tag = "code", content = "message")]
pub enum HelperError {
    #[error("Invalid argument: {0}")]
    InvalidArgument(String),

    #[error("Window not found: {0}")]
    NotFound(String),

    #[error("Access denied: {0}")]
    AccessDenied(String),

    #[error("Window is minimized: {0}")]
    Minimized(String),

    #[error("Operation timed out: {0}")]
    Timeout(String),

    #[error("Service unavailable: {0}")]
    Unavailable(String),

    #[error("Internal error: {0}")]
    Internal(String),
}

impl From<windows::core::Error> for HelperError {
    fn from(err: windows::core::Error) -> Self {
        match err.code().0 as u32 {
            0x80070005 => HelperError::AccessDenied(format!("Windows error: {}", err)),
            0x80070006 => HelperError::NotFound(format!("Invalid handle: {}", err)),
            _ => HelperError::Internal(format!("Windows error: {}", err)),
        }
    }
}

impl From<anyhow::Error> for HelperError {
    fn from(err: anyhow::Error) -> Self {
        HelperError::Internal(err.to_string())
    }
}

impl From<image::ImageError> for HelperError {
    fn from(err: image::ImageError) -> Self {
        HelperError::Internal(format!("Image processing error: {}", err))
    }
}

impl From<std::io::Error> for HelperError {
    fn from(err: std::io::Error) -> Self {
        HelperError::Internal(format!("IO error: {}", err))
    }
}

pub type Result<T> = std::result::Result<T, HelperError>;
