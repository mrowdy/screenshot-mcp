use windows::Win32::{Foundation::*, UI::HiDpi::*};

use crate::errors::{HelperError, Result};

pub fn init_dpi_awareness() -> Result<()> {
    unsafe {
        let context = DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2;
        let result = SetProcessDpiAwarenessContext(context);
        if result.is_ok() {
            Ok(())
        } else {
            Err(HelperError::Internal(
                "Failed to set DPI awareness context".to_string(),
            ))
        }
    }
}

pub fn get_window_dpi(hwnd: HWND) -> Result<u32> {
    unsafe {
        let dpi = GetDpiForWindow(hwnd);
        if dpi == 0 {
            return Err(HelperError::Internal(
                "Failed to get DPI for window".to_string(),
            ));
        }
        Ok(dpi)
    }
}

pub fn scale_rect_to_physical(
    logical_rect: &windows::Win32::Foundation::RECT,
    dpi: u32,
) -> windows::Win32::Foundation::RECT {
    let scale_factor = dpi as f64 / 96.0;

    windows::Win32::Foundation::RECT {
        left: (logical_rect.left as f64 * scale_factor) as i32,
        top: (logical_rect.top as f64 * scale_factor) as i32,
        right: (logical_rect.right as f64 * scale_factor) as i32,
        bottom: (logical_rect.bottom as f64 * scale_factor) as i32,
    }
}
