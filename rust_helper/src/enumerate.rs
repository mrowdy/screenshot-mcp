use std::ffi::OsString;
use std::os::windows::ffi::OsStringExt;

use windows::{
    core::PWSTR,
    Win32::{Foundation::*, System::Threading::*, UI::WindowsAndMessaging::*},
};

use crate::dpi::{get_window_dpi, scale_rect_to_physical};
use crate::errors::{HelperError, Result};
use crate::ipc::{Window, WindowRect};

struct EnumWindowsData {
    windows: Vec<Window>,
    z_order: u32,
}

extern "system" fn enum_windows_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
    unsafe {
        let data = &mut *(lparam.0 as *mut EnumWindowsData);

        if let Ok(window) = collect_window_info(hwnd, data.z_order) {
            data.windows.push(window);
            data.z_order += 1;
        }

        TRUE
    }
}

pub fn list_open_windows() -> Result<Vec<Window>> {
    let mut data = EnumWindowsData {
        windows: Vec::new(),
        z_order: 0,
    };

    unsafe {
        let result = EnumWindows(
            Some(enum_windows_proc),
            LPARAM(&mut data as *mut _ as isize),
        );

        if result.is_err() {
            return Err(HelperError::Internal(
                "Failed to enumerate windows".to_string(),
            ));
        }
    }

    Ok(data.windows)
}

pub unsafe fn collect_window_info(hwnd: HWND, z_order: u32) -> Result<Window> {
    if !IsWindowVisible(hwnd).as_bool() {
        return Err(HelperError::Internal("Window not visible".to_string()));
    }

    let mut rect = RECT::default();
    if GetWindowRect(hwnd, &mut rect).is_err() {
        return Err(HelperError::Internal(
            "Failed to get window rect".to_string(),
        ));
    }

    if rect.right - rect.left <= 0 || rect.bottom - rect.top <= 0 {
        return Err(HelperError::Internal("Window has zero size".to_string()));
    }

    let title = get_window_title(hwnd)?;
    let pid = get_window_process_id(hwnd)?;
    let exe_path = get_process_executable_path(pid).ok();
    let is_minimized = IsIconic(hwnd).as_bool();

    let dpi = get_window_dpi(hwnd).unwrap_or(96);
    let physical_rect = scale_rect_to_physical(&rect, dpi);

    Ok(Window {
        hwnd: format!("0x{:08X}", hwnd.0 as u32),
        pid,
        title,
        rect: WindowRect {
            x: physical_rect.left,
            y: physical_rect.top,
            width: physical_rect.right - physical_rect.left,
            height: physical_rect.bottom - physical_rect.top,
        },
        is_visible: true,
        is_minimized,
        z_order,
        exe_path,
    })
}

unsafe fn get_window_title(hwnd: HWND) -> Result<String> {
    let mut buffer = [0u16; 512];
    let length = GetWindowTextW(hwnd, &mut buffer);

    if length == 0 {
        return Ok(String::new());
    }

    let title = OsString::from_wide(&buffer[..length as usize])
        .to_string_lossy()
        .to_string();

    Ok(title)
}

unsafe fn get_window_process_id(hwnd: HWND) -> Result<u32> {
    let mut pid = 0u32;
    GetWindowThreadProcessId(hwnd, Some(&mut pid));

    if pid == 0 {
        return Err(HelperError::Internal(
            "Failed to get process ID".to_string(),
        ));
    }

    Ok(pid)
}

unsafe fn get_process_executable_path(pid: u32) -> Result<String> {
    let process_handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid)?;

    if process_handle.is_invalid() {
        return Err(HelperError::AccessDenied(
            "Cannot open process for path query".to_string(),
        ));
    }

    let mut buffer = [0u16; 1024];
    let mut buffer_size = buffer.len() as u32;

    let result = QueryFullProcessImageNameW(
        process_handle,
        PROCESS_NAME_WIN32,
        PWSTR(buffer.as_mut_ptr()),
        &mut buffer_size,
    );

    let _ = CloseHandle(process_handle);

    if result.is_err() {
        return Err(HelperError::Internal(
            "Failed to query process image name".to_string(),
        ));
    }

    let path = OsString::from_wide(&buffer[..buffer_size as usize])
        .to_string_lossy()
        .to_string();

    Ok(path)
}

pub fn find_window_by_hwnd(hwnd_str: &str) -> Result<HWND> {
    let hwnd_value = if hwnd_str.starts_with("0x") || hwnd_str.starts_with("0X") {
        u32::from_str_radix(&hwnd_str[2..], 16)
    } else {
        hwnd_str.parse::<u32>()
    }
    .map_err(|_| HelperError::InvalidArgument(format!("Invalid HWND format: {}", hwnd_str)))?;

    let hwnd = HWND(hwnd_value as isize as *mut std::ffi::c_void);

    unsafe {
        if !IsWindow(hwnd).as_bool() {
            return Err(HelperError::NotFound(format!(
                "Window not found: {}",
                hwnd_str
            )));
        }
    }

    Ok(hwnd)
}

pub fn find_window_by_pid(target_pid: u32) -> Result<HWND> {
    let windows = list_open_windows()?;

    let matching_windows: Vec<_> = windows
        .into_iter()
        .filter(|w| w.pid == target_pid && w.is_visible && !w.is_minimized)
        .collect();

    if matching_windows.is_empty() {
        return Err(HelperError::NotFound(format!(
            "No visible windows found for PID {}",
            target_pid
        )));
    }

    let topmost_window = matching_windows
        .into_iter()
        .min_by_key(|w| w.z_order)
        .unwrap();

    find_window_by_hwnd(&topmost_window.hwnd)
}
