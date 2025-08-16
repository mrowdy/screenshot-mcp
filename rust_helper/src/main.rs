mod capture;
mod dpi;
mod encode;
mod enumerate;
mod errors;
mod ipc;

use std::io::{self, Write};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader as AsyncBufReader};

use crate::capture::CaptureManager;
use crate::dpi::init_dpi_awareness;
use crate::enumerate::list_open_windows;
use crate::errors::HelperError;
use crate::ipc::*;

#[tokio::main]
async fn main() -> std::result::Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();

    if args.len() < 2 || args[1] != "--stdio" {
        eprintln!("Usage: {} --stdio", args[0]);
        std::process::exit(1);
    }

    if let Err(e) = init_dpi_awareness() {
        eprintln!("Warning: Failed to set DPI awareness: {}", e);
    }

    let ready_msg = ReadyMessage {
        msg_type: "ready".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    };

    let ready_json = serde_json::to_string(&ready_msg)?;
    println!("{}", ready_json);
    io::stdout().flush()?;

    let capture_manager = match CaptureManager::new() {
        Ok(manager) => manager,
        Err(e) => {
            eprintln!("Warning: Failed to initialize capture manager: {}", e);
            return Ok(());
        }
    };

    let stdin = tokio::io::stdin();
    let mut reader = AsyncBufReader::new(stdin).lines();
    let mut stdout = tokio::io::stdout();

    while let Ok(Some(line)) = reader.next_line().await {
        if line.trim().is_empty() {
            continue;
        }

        match process_request(&line, &capture_manager).await {
            Ok(response_json) => {
                stdout.write_all(response_json.as_bytes()).await?;
                stdout.write_all(b"\n").await?;
                stdout.flush().await?;
            }
            Err(e) => {
                eprintln!("Error processing request: {}", e);
            }
        }
    }

    Ok(())
}

async fn process_request(
    line: &str,
    capture_manager: &CaptureManager,
) -> std::result::Result<String, Box<dyn std::error::Error>> {
    let request: Request = serde_json::from_str(line)?;

    let response = match request.method.as_str() {
        "list_open_windows" => handle_list_windows(request.id).await,
        "screenshot_window" => {
            handle_screenshot_window(request.id, request.params, capture_manager).await
        }
        "screenshot_desktop" => handle_screenshot_desktop(request.id, request.params).await,
        _ => Response::Error {
            id: request.id,
            error: HelperError::InvalidArgument(format!("Unknown method: {}", request.method)),
        },
    };

    Ok(serde_json::to_string(&response)?)
}

async fn handle_list_windows(id: uuid::Uuid) -> Response {
    match list_open_windows() {
        Ok(windows) => Response::Success {
            id,
            result: serde_json::to_value(ListWindowsResult { windows }).unwrap(),
        },
        Err(error) => Response::Error { id, error },
    }
}

async fn handle_screenshot_window(
    id: uuid::Uuid,
    params: serde_json::Value,
    capture_manager: &CaptureManager,
) -> Response {
    let screenshot_params: ScreenshotWindowParams = match serde_json::from_value(params) {
        Ok(params) => params,
        Err(e) => {
            return Response::Error {
                id,
                error: HelperError::InvalidArgument(format!("Invalid parameters: {}", e)),
            }
        }
    };

    match capture_manager.screenshot_window(screenshot_params) {
        Ok(image) => Response::Success {
            id,
            result: serde_json::to_value(ScreenshotWindowResult { image }).unwrap(),
        },
        Err(error) => Response::Error { id, error },
    }
}

async fn handle_screenshot_desktop(id: uuid::Uuid, _params: serde_json::Value) -> Response {
    Response::Error {
        id,
        error: HelperError::Unavailable("Desktop capture not implemented yet".to_string()),
    }
}
