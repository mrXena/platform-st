"""Compile STM32 platform objects against the matching official SDK headers."""

import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path.cwd()
FIXTURES = Path(__file__).resolve().parent
ST = "https://github.com/STMicroelectronics"
# Cube release, immutable Cube revision, CPU, device macro suffix, and fixture options.
CHIPS = {
    "f103": ("v1.8.7", "d12e75247d5bcedc734f829b394517ab4c2726e3", "cortex-m3",
             "xB",
             "GPIO DMA WDT", ""),
    "f407": ("v1.28.1", "83778d5c95cb01695c7facbf095db3ab445532ea", "cortex-m4",
             "xx",
             "GPIO DMA UART SPI I2C TMR PWM ADC DAC WDT",
             "UART_STREAM SPI_STREAM ADC_STREAM DAC_STREAM"),
    "h563": ("v1.7.0", "4e039436d8561003a1d88b78a1520f3f81eadd24", "cortex-m33",
             "xx",
             "GPIO DMA UART SPI I2C FLASH ETH",
             "UART_STREAM SPI_STREAM ETH_STREAM"),
    "h743": ("v1.12.1", "f5c0b7a2b1f6eb26fde150f72edb2d7deb647066", "cortex-m7",
             "xx",
             "GPIO I2C", ""),
}
CACHE = {"h563": ("DCACHE", "ICACHE"), "h743": ("DCACHE", "ICACHE")}
HAL_MODULES = {
    "GPIO": "GPIO", "DMA": "DMA", "UART": "UART", "SPI": "SPI", "I2C": "I2C",
    "TMR": "TIM", "PWM": "TIM", "ADC": "ADC", "DAC": "DAC", "WDT": "IWDG",
    "ETH": "ETH", "FLASH": "FLASH",
}


def sdk_headers(work, family, revision):
    """Prepare CMSIS, HAL and device headers from the same Cube revision."""
    from ci.common.sdk_cache import headers

    cube = work / "cube"
    core = "Drivers/CMSIS/Include"
    modules = (
        ("hal", f"Drivers/STM32{family}xx_HAL_Driver", "Inc"),
        ("device", f"Drivers/CMSIS/Device/ST/STM32{family}xx", "Include"),
    )
    links = headers(cube, f"{ST}/STM32Cube{family}.git", revision, (core,),
                    recursive=True, submodules=tuple(path for _, path, _ in modules))
    includes = [cube / core]
    for name, path, folder in modules:
        pin = links[path]
        headers(work / name, pin["url"], pin["revision"], (folder,),
                recursive=True)
        includes.append(work / name / folder)
    return includes


def compile_platform(chip, cc, work, upstream, jobs=None):
    from ci.common.build import compile_objects

    version, revision, cpu, suffix, driver_list, stream_list = CHIPS[chip]
    family = chip[:2].upper()
    drivers = driver_list.split()
    streams = stream_list.split()
    if upstream:
        version, revision = "default branch", "HEAD"
    print(f"STM32{chip.upper()}: STM32Cube{family} {version} ({revision})",
          flush=True)
    includes = sdk_headers(work, family, revision)
    if os.environ.get("MRX_CI_PROGRESS"):
        print("[ci] Progress: Generating configuration", flush=True)
    gen = work / "mrX"
    gen.mkdir()
    hal_name = f"stm32{family.lower()}xx_hal"
    config = work / ".config"
    enabled = [
        "CLOCK_HIRES", "IRQ", "IRQ_DEFER", "TRACE", "DRIVER",
        *(f"DRIVER_{driver}" for driver in drivers + streams),
        *CACHE.get(chip, ()),
    ]
    config.write_text(
        "".join(f"CONFIG_MR_USE_{option}=y\n" for option in enabled)
        + f'CONFIG_MR_CFG_STM32_HAL_HEADER="{hal_name}.h"\n'
        + "# CONFIG_MR_USE_TEST is not set\n", encoding="utf-8")

    def generate(*args):
        subprocess.run([sys.executable, "scripts", *args], cwd=ROOT, check=True,
                       timeout=60)

    generate("kconfig", "--no-ui", "-k", "Kconfig", "-c", config, "-o",
             gen / "mr_config.h")
    generate("htc", "--no-cpp", "--require-binding", "--strict-bindings",
             "-i", FIXTURES / f"{chip}.hts", "-o",
             gen / "mr_hardgen.h")
    actual = (gen / "mr_config.h").read_text(encoding="utf-8")
    missing = set(["STM32", *enabled]) - set(
        re.findall(r"^#define MR_USE_(\w+)\b", actual, re.M))
    if missing:
        raise RuntimeError(
            f"Kconfig disabled requested options: {', '.join(sorted(missing))}")

    modules = {"CORTEX", "RCC", "FLASH", "PWR",
               *(HAL_MODULES[driver] for driver in drivers),
               *CACHE.get(chip, ())}
    # The HAL I2C handle uses DMA_HandleTypeDef even for polling transfers.
    if "I2C" in modules:
        modules.add("DMA")
    hal_config = (includes[1] / f"{hal_name}_conf_template.h").read_text(
        encoding="utf-8")
    hal_config = re.sub(r"^#define\s+HAL_(\w+)_MODULE_ENABLED\b[^\n]*",
                        lambda match: match[0] if match[1] in modules else "",
                        hal_config, flags=re.M)
    if "ETH" in modules:
        hal_config, count = re.subn(
            r"^(#define\s+USE_HAL_ETH_REGISTER_CALLBACKS\s+)0U?\b",
            r"\g<1>1U", hal_config, flags=re.M)
        if count != 1:
            raise RuntimeError(
                "HAL configuration template did not enable Ethernet callbacks")
    (work / f"{hal_name}_conf.h").write_text(hal_config, encoding="utf-8")

    flags = [
        f"-mcpu={cpu}", "-mthumb", f"-DSTM32{chip.upper()}{suffix}",
        "-DUSE_HAL_DRIVER",
        "-std=gnu11", "-Os", "-Wall", "-Wextra", "-ftrack-macro-expansion=0",
        "-I", work, "-I", ROOT / "include", "-include", FIXTURES / "board.h",
    ]
    for include in includes:
        flags.extend(("-isystem", include))
    platform = ROOT / "platform"
    sources = sorted(platform.glob("*.c")) + sorted(
        (platform / "port").glob("*.c"))
    sources += [platform / "drivers" / driver.lower() / f"{driver.lower()}.c"
                for driver in drivers]

    return compile_objects(ROOT, work, cc, flags,
                           [source.relative_to(ROOT) for source in sources],
                           "STM32", jobs)
