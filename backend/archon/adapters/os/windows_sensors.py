"""Windows readings that need no administrator rights. Query only: nothing is changed."""

import ctypes
import logging
import sys
from dataclasses import dataclass
from typing import Any

from archon.core.contracts.system import TemperatureReading

log = logging.getLogger(__name__)

# The ACPI thermal zone performance counter, in tenths of a kelvin.
_THERMAL_COUNTER = r"\Thermal Zone Information(*)\High Precision Temperature"
_PDH_FMT_DOUBLE = 0x200
_PDH_MORE_DATA = 0x800007D2


@dataclass
class BatteryWear:
    health_percent: float
    cycle_count: int | None


def thermal_reading(name: str, tenths_kelvin: float) -> TemperatureReading | None:
    celsius = round(tenths_kelvin / 10 - 273.15, 1)
    if not 0 < celsius < 130:  # firmware sometimes reports nonsense
        return None
    return TemperatureReading(label=name.strip("\\_ "), celsius=celsius)


class _CounterItem(ctypes.Structure):
    """PDH_FMT_COUNTERVALUE_ITEM_W holding a double."""

    _fields_ = (("name", ctypes.c_wchar_p), ("status", ctypes.c_uint32), ("value", ctypes.c_double))


def thermal_zones() -> list[TemperatureReading]:
    if sys.platform != "win32":
        return []
    pdh = ctypes.WinDLL("pdh")
    pointer = ctypes.c_void_p
    pdh.PdhOpenQueryW.argtypes = [pointer, pointer, pointer]
    pdh.PdhAddEnglishCounterW.argtypes = [pointer, ctypes.c_wchar_p, pointer, pointer]
    pdh.PdhCollectQueryData.argtypes = [pointer]
    pdh.PdhGetFormattedCounterArrayW.argtypes = [
        pointer,
        ctypes.c_uint32,
        pointer,
        pointer,
        pointer,
    ]
    pdh.PdhCloseQuery.argtypes = [pointer]

    query, counter = pointer(), pointer()
    if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)):
        return []
    try:
        if pdh.PdhAddEnglishCounterW(query, _THERMAL_COUNTER, None, ctypes.byref(counter)):
            return []  # this machine has no thermal zone counter
        if pdh.PdhCollectQueryData(query):
            return []
        size, count = ctypes.c_uint32(0), ctypes.c_uint32(0)
        status = pdh.PdhGetFormattedCounterArrayW(
            counter, _PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), None
        )
        if status & 0xFFFFFFFF != _PDH_MORE_DATA:
            return []
        buffer = ctypes.create_string_buffer(size.value)
        if pdh.PdhGetFormattedCounterArrayW(
            counter, _PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), buffer
        ):
            return []
        items = ctypes.cast(buffer, ctypes.POINTER(_CounterItem))
        readings = (thermal_reading(items[i].name, items[i].value) for i in range(count.value))
        return [r for r in readings if r is not None]
    finally:
        pdh.PdhCloseQuery(query)


class _Guid(ctypes.Structure):
    _fields_ = (
        ("data1", ctypes.c_uint32),
        ("data2", ctypes.c_uint16),
        ("data3", ctypes.c_uint16),
        ("data4", ctypes.c_ubyte * 8),
    )


class _InterfaceData(ctypes.Structure):
    _fields_ = (
        ("size", ctypes.c_uint32),
        ("class_guid", _Guid),
        ("flags", ctypes.c_uint32),
        ("reserved", ctypes.c_void_p),
    )


class _QueryInformation(ctypes.Structure):
    _fields_ = (("tag", ctypes.c_uint32), ("level", ctypes.c_int), ("at_rate", ctypes.c_int32))


class _BatteryInformation(ctypes.Structure):
    _fields_ = (
        ("capabilities", ctypes.c_uint32),
        ("technology", ctypes.c_ubyte),
        ("reserved", ctypes.c_ubyte * 3),
        ("chemistry", ctypes.c_ubyte * 4),
        ("designed_capacity", ctypes.c_uint32),
        ("full_charged_capacity", ctypes.c_uint32),
        ("default_alert1", ctypes.c_uint32),
        ("default_alert2", ctypes.c_uint32),
        ("critical_bias", ctypes.c_uint32),
        ("cycle_count", ctypes.c_uint32),
    )


# GUID_DEVCLASS_BATTERY {72631e54-78a4-11d0-bcf7-00aa00b7b32a}
_BATTERY_CLASS = _Guid(
    0x72631E54, 0x78A4, 0x11D0, (ctypes.c_ubyte * 8)(0xBC, 0xF7, 0, 0xAA, 0, 0xB7, 0xB3, 0x2A)
)
_IOCTL_QUERY_TAG = 0x294040
_IOCTL_QUERY_INFORMATION = 0x294044
_UNKNOWN_CAPACITY = 0xFFFFFFFF


def wear_from(designed: int, full: int, cycles: int) -> BatteryWear | None:
    if designed in (0, _UNKNOWN_CAPACITY) or full in (0, _UNKNOWN_CAPACITY):
        return None
    # A new battery can hold slightly more than its rating; cap at 100.
    return BatteryWear(round(min(full / designed * 100, 100.0), 1), cycles or None)


def battery_wear() -> BatteryWear | None:
    """Ask the battery driver for design and current capacity."""
    if sys.platform != "win32":
        return None

    from ctypes import wintypes

    setup = ctypes.WinDLL("setupapi", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    handle_t, dword_t = wintypes.HANDLE, wintypes.DWORD
    dword_p, pointer = ctypes.POINTER(dword_t), ctypes.c_void_p

    setup.SetupDiGetClassDevsW.restype = handle_t
    setup.SetupDiGetClassDevsW.argtypes = [pointer, wintypes.LPCWSTR, wintypes.HWND, dword_t]
    setup.SetupDiEnumDeviceInterfaces.argtypes = [handle_t, pointer, pointer, dword_t, pointer]
    setup.SetupDiGetDeviceInterfaceDetailW.argtypes = [
        handle_t,
        pointer,
        pointer,
        dword_t,
        dword_p,
        pointer,
    ]
    setup.SetupDiDestroyDeviceInfoList.argtypes = [handle_t]
    kernel.CreateFileW.restype = handle_t
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        dword_t,
        dword_t,
        pointer,
        dword_t,
        dword_t,
        handle_t,
    ]
    kernel.DeviceIoControl.argtypes = [
        handle_t,
        dword_t,
        pointer,
        dword_t,
        pointer,
        dword_t,
        dword_p,
        pointer,
    ]
    kernel.CloseHandle.argtypes = [handle_t]
    invalid = handle_t(-1).value

    present_interfaces = 0x02 | 0x10  # DIGCF_PRESENT | DIGCF_DEVICEINTERFACE
    devices = setup.SetupDiGetClassDevsW(
        ctypes.byref(_BATTERY_CLASS), None, None, present_interfaces
    )
    if devices == invalid:
        return None
    try:
        data = _InterfaceData(size=ctypes.sizeof(_InterfaceData))
        if not setup.SetupDiEnumDeviceInterfaces(
            devices, None, ctypes.byref(_BATTERY_CLASS), 0, ctypes.byref(data)
        ):
            return None
        needed = dword_t()
        setup.SetupDiGetDeviceInterfaceDetailW(
            devices, ctypes.byref(data), None, 0, ctypes.byref(needed), None
        )
        if needed.value <= 4:
            return None
        detail = ctypes.create_string_buffer(needed.value)
        # cbSize of SP_DEVICE_INTERFACE_DETAIL_DATA_W
        ctypes.c_uint32.from_buffer(detail).value = 8 if ctypes.sizeof(pointer) == 8 else 6
        if not setup.SetupDiGetDeviceInterfaceDetailW(
            devices, ctypes.byref(data), detail, needed, None, None
        ):
            return None
        path = ctypes.wstring_at(ctypes.addressof(detail) + 4)

        # GENERIC_READ only, shared read/write, OPEN_EXISTING.
        battery = kernel.CreateFileW(path, 0x80000000, 0x01 | 0x02, None, 3, 0, None)
        if battery == invalid:
            return None
        try:
            returned = dword_t()

            def control(code: int, source: Any, target: Any) -> bool:
                return bool(
                    kernel.DeviceIoControl(
                        battery,
                        code,
                        ctypes.byref(source),
                        ctypes.sizeof(source),
                        ctypes.byref(target),
                        ctypes.sizeof(target),
                        ctypes.byref(returned),
                        None,
                    )
                )

            wait, tag = dword_t(0), dword_t()
            if not control(_IOCTL_QUERY_TAG, wait, tag):
                return None
            query = _QueryInformation(tag=tag.value, level=0, at_rate=0)
            info = _BatteryInformation()
            if not control(_IOCTL_QUERY_INFORMATION, query, info):
                return None
            return wear_from(info.designed_capacity, info.full_charged_capacity, info.cycle_count)
        finally:
            kernel.CloseHandle(battery)
    finally:
        setup.SetupDiDestroyDeviceInfoList(devices)
