use std::mem;
use std::time::Duration;

use windows::Win32::{Foundation::*, Graphics::Gdi::*, UI::WindowsAndMessaging::*};

use crate::encode::{encode_image_to_base64, ImageFormat};
use crate::enumerate::{find_window_by_hwnd, find_window_by_pid};
use crate::errors::{HelperError, Result};
use crate::ipc::{Image, ScreenshotWindowParams, Window};

pub struct CaptureManager {}

impl CaptureManager {
    pub fn new() -> Result<Self> {
        Ok(Self {})
    }

    pub fn screenshot_window(&self, params: ScreenshotWindowParams) -> Result<Image> {
        let hwnd = if let Some(hwnd_str) = params.hwnd {
            find_window_by_hwnd(&hwnd_str)?
        } else if let Some(pid) = params.pid {
            find_window_by_pid(pid)?
        } else {
            return Err(HelperError::InvalidArgument(
                "Either hwnd or pid must be provided".to_string(),
            ));
        };

        unsafe {
            if !IsWindow(hwnd).as_bool() {
                return Err(HelperError::NotFound("Window no longer exists".to_string()));
            }

            if IsIconic(hwnd).as_bool() {
                return Err(HelperError::Minimized("Window is minimized".to_string()));
            }

            if !IsWindowVisible(hwnd).as_bool() {
                return Err(HelperError::NotFound("Window is not visible".to_string()));
            }

            // Bring the window to the foreground
            let _ = SetForegroundWindow(hwnd);
            let _ = BringWindowToTop(hwnd);

            // Give the window a moment to come to the front
            std::thread::sleep(Duration::from_millis(200));
        }

        let mut window_info = unsafe { crate::enumerate::collect_window_info(hwnd, 0)? };

        // Update window_info with client area dimensions for accurate reporting
        unsafe {
            let mut client_rect = RECT::default();
            if GetClientRect(hwnd, &mut client_rect).is_ok() {
                window_info.rect.width = client_rect.right - client_rect.left;
                window_info.rect.height = client_rect.bottom - client_rect.top;
            }
        }

        let format = ImageFormat::from_str(&params.format.unwrap_or_else(|| "png".to_string()))?;

        // For now, use PrintWindow directly as it's more reliable
        self.capture_with_print_window(hwnd, &window_info, &format, params.quality)
    }

    fn capture_with_print_window(
        &self,
        hwnd: HWND,
        window_info: &Window,
        format: &ImageFormat,
        quality: Option<u8>,
    ) -> Result<Image> {
        unsafe {
            let width = window_info.rect.width;
            let height = window_info.rect.height;

            if width <= 0 || height <= 0 {
                return Err(HelperError::Internal(
                    "Invalid window dimensions".to_string(),
                ));
            }

            // Create a memory DC compatible with the screen
            let hdc_screen = GetDC(HWND::default());
            if hdc_screen.is_invalid() {
                return Err(HelperError::Internal("Cannot get screen DC".to_string()));
            }

            let hdc_mem = CreateCompatibleDC(hdc_screen);
            if hdc_mem.is_invalid() {
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal(
                    "Cannot create compatible DC".to_string(),
                ));
            }

            let hbitmap = CreateCompatibleBitmap(hdc_screen, width, height);
            if hbitmap.is_invalid() {
                let _ = DeleteDC(hdc_mem);
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal(
                    "Cannot create compatible bitmap".to_string(),
                ));
            }

            let old_bitmap = SelectObject(hdc_mem, hbitmap);

            // Fill with white background first
            let white_brush = CreateSolidBrush(COLORREF(0x00FFFFFF));
            let rect = RECT {
                left: 0,
                top: 0,
                right: width,
                bottom: height,
            };
            FillRect(hdc_mem, &rect, white_brush);
            let _ = DeleteObject(white_brush);

            // Get window client area instead of full window rect
            let mut client_rect = RECT::default();
            if GetClientRect(hwnd, &mut client_rect).is_err() {
                let _ = SelectObject(hdc_mem, old_bitmap);
                let _ = DeleteObject(hbitmap);
                let _ = DeleteDC(hdc_mem);
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal(
                    "Failed to get client rect".to_string(),
                ));
            }

            // Convert client coordinates to screen coordinates
            let mut top_left = POINT { x: 0, y: 0 };
            if !ClientToScreen(hwnd, &mut top_left).as_bool() {
                let _ = SelectObject(hdc_mem, old_bitmap);
                let _ = DeleteObject(hbitmap);
                let _ = DeleteDC(hdc_mem);
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal(
                    "Failed to convert coordinates".to_string(),
                ));
            }

            // Calculate actual client area dimensions
            let client_width = client_rect.right - client_rect.left;
            let client_height = client_rect.bottom - client_rect.top;

            // Recreate bitmap with correct client area size
            let _ = SelectObject(hdc_mem, old_bitmap);
            let _ = DeleteObject(hbitmap);

            let client_bitmap = CreateCompatibleBitmap(hdc_screen, client_width, client_height);
            if client_bitmap.is_invalid() {
                let _ = DeleteDC(hdc_mem);
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal(
                    "Cannot create client bitmap".to_string(),
                ));
            }

            let old_client_bitmap = SelectObject(hdc_mem, client_bitmap);

            // Fill with white background
            let white_brush = CreateSolidBrush(COLORREF(0x00FFFFFF));
            let fill_rect = RECT {
                left: 0,
                top: 0,
                right: client_width,
                bottom: client_height,
            };
            FillRect(hdc_mem, &fill_rect, white_brush);
            let _ = DeleteObject(white_brush);

            // Capture only the client area from screen
            let success = BitBlt(
                hdc_mem,
                0,
                0,
                client_width,
                client_height,
                hdc_screen,
                top_left.x,
                top_left.y,
                SRCCOPY,
            );

            if success.is_err() {
                let _ = SelectObject(hdc_mem, old_client_bitmap);
                let _ = DeleteObject(client_bitmap);
                let _ = DeleteDC(hdc_mem);
                let _ = ReleaseDC(HWND::default(), hdc_screen);
                return Err(HelperError::Internal("Screen capture failed".to_string()));
            }

            let bitmap_data =
                self.extract_bitmap_data(client_bitmap, client_width as u32, client_height as u32)?;

            let _ = SelectObject(hdc_mem, old_client_bitmap);
            let _ = DeleteObject(client_bitmap);
            let _ = DeleteDC(hdc_mem);
            let _ = ReleaseDC(HWND::default(), hdc_screen);

            let encoded = encode_image_to_base64(
                &bitmap_data,
                client_width as u32,
                client_height as u32,
                format.clone(),
                quality,
            )?;

            Ok(Image {
                mime_type: format.mime_type().to_string(),
                width: client_width as u32,
                height: client_height as u32,
                data_base64: encoded,
                window: Some(window_info.clone()),
            })
        }
    }

    fn extract_bitmap_data(&self, hbitmap: HBITMAP, width: u32, height: u32) -> Result<Vec<u8>> {
        unsafe {
            let mut bitmap_info = BITMAPINFO {
                bmiHeader: BITMAPINFOHEADER {
                    biSize: mem::size_of::<BITMAPINFOHEADER>() as u32,
                    biWidth: width as i32,
                    biHeight: -(height as i32), // Negative for top-down DIB
                    biPlanes: 1,
                    biBitCount: 32,
                    biCompression: BI_RGB.0,
                    biSizeImage: 0,
                    biXPelsPerMeter: 0,
                    biYPelsPerMeter: 0,
                    biClrUsed: 0,
                    biClrImportant: 0,
                },
                bmiColors: [RGBQUAD::default(); 1],
            };

            let hdc = CreateCompatibleDC(HDC::default());
            if hdc.is_invalid() {
                return Err(HelperError::Internal("Cannot create DC".to_string()));
            }

            let data_size = (width * height * 4) as usize;
            let mut bitmap_data = vec![0u8; data_size];

            let result = GetDIBits(
                hdc,
                hbitmap,
                0,
                height,
                Some(bitmap_data.as_mut_ptr() as *mut _),
                &mut bitmap_info,
                DIB_RGB_COLORS,
            );

            let _ = DeleteDC(hdc);

            if result == 0 {
                return Err(HelperError::Internal("GetDIBits failed".to_string()));
            }

            let mut rgba_data = Vec::with_capacity(data_size);
            for chunk in bitmap_data.chunks_exact(4) {
                rgba_data.push(chunk[2]); // R
                rgba_data.push(chunk[1]); // G
                rgba_data.push(chunk[0]); // B
                rgba_data.push(chunk[3]); // A
            }

            Ok(rgba_data)
        }
    }
}
