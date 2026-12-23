import Domoticz
import toonapilib
import time
import traceback


class Singleton(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class DeviceContainer(metaclass=Singleton):

    def __init__(self):
        self._devices = []

    @property
    def devices(self):
        return self._devices

    def add_device(self, device):
        self._devices.append(device)

    def on_command(self, unit, command, level, hue):
        dev = next(
            (device for device in self._devices if device.unit == unit),
            None
        )

        if dev is not None:
            dev.on_command(unit, command, level, hue)

    def update(self):
        cycle_start = time.perf_counter()
        total_devices = len(self._devices)

        Domoticz.Log(
            "[ToonDiag] Starting update cycle "
            f"({total_devices} devices)"
        )

        for index, my_device in enumerate(self._devices, start=1):

            device_name = getattr(
                my_device, "name", my_device.__class__.__name__
            )

            device_type = my_device.__class__.__name__
            device_unit = getattr(my_device, "unit", "?")

            label = (
                f"{device_name} "
                f"[{device_type}, Unit {device_unit}]"
            )

            device_start = time.perf_counter()
            completed = False

            Domoticz.Log(
                f"[ToonDiag] START {index}/{total_devices}: {label}"
            )

            try:
                my_device.update()
                completed = True

            except Exception as ex:
                duration = time.perf_counter() - device_start

                Domoticz.Error(
                    f"[ToonDiag] EXCEPTION in {label} "
                    f"after {duration:.3f}s: "
                    f"{type(ex).__name__}: {ex}"
                )

                for line in traceback.format_exc().splitlines():
                    Domoticz.Error(f"[ToonDiag] {line}")

                # Preserve original exception behavior.
                raise

            finally:
                duration = time.perf_counter() - device_start

                if completed:
                    Domoticz.Log(
                        f"[ToonDiag] END   {index}/{total_devices}: "
                        f"{label} ({duration:.3f}s)"
                    )
                else:
                    Domoticz.Error(
                        f"[ToonDiag] FAILED {index}/{total_devices}: "
                        f"{label} ({duration:.3f}s)"
                    )

        cycle_duration = time.perf_counter() - cycle_start

        Domoticz.Log(
            "[ToonDiag] Update cycle completed "
            f"in {cycle_duration:.3f}s"
        )


container = DeviceContainer()
