use serde::{Deserialize, Serialize};
use uuid::Uuid;

use crate::errors::HelperError;

#[derive(Debug, Serialize, Deserialize)]
pub struct Request {
    pub id: Uuid,
    pub method: String,
    pub params: serde_json::Value,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(untagged)]
pub enum Response {
    Success { id: Uuid, result: serde_json::Value },
    Error { id: Uuid, error: HelperError },
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ReadyMessage {
    #[serde(rename = "type")]
    pub msg_type: String,
    pub version: String,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct WindowRect {
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Window {
    pub hwnd: String,
    pub pid: u32,
    pub title: String,
    pub rect: WindowRect,
    pub is_visible: bool,
    pub is_minimized: bool,
    pub z_order: u32,
    pub exe_path: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Image {
    pub mime_type: String,
    pub width: u32,
    pub height: u32,
    pub data_base64: String,
    pub window: Option<Window>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ListWindowsResult {
    pub windows: Vec<Window>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ScreenshotWindowParams {
    pub hwnd: Option<String>,
    pub pid: Option<u32>,
    pub format: Option<String>,
    pub quality: Option<u8>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ScreenshotWindowResult {
    pub image: Image,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ScreenshotDesktopParams {
    pub display: Option<u32>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ScreenshotDesktopResult {
    pub image: Image,
}
