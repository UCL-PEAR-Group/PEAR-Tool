# PEAR V2 desktop setup

The primary development target is an **Arch Linux x86-64 desktop**. Ubuntu and native Windows x64 use the same launcher, Qt Quick files and C++20 source. The software branch is `prototype/2-v2-pump-handler`. The simulation covers prescribed motion and ideal displacement. An independent workspace screens STEP parts for machining. It has no hardware connection.

Choose the instructions for your machine. Use a new directory if you already have a checkout or the earlier preview ZIP. The GitHub version includes the Qt viewer, so the earlier bundle and its launcher are unnecessary. The first setup needs network access. Run the project as your regular user.

**Verification status.** The clean-clone build and offscreen Qt tests ran on Debian 13 x86-64. Windows x64 desktop wheels resolved in a dependency dry run. Native Arch, Ubuntu and Windows execution still need checking. Run the included checks on each new host before relying on its output.

## Arch Linux

On an up-to-date graphical installation, install the missing build and Qt runtime libraries. This uses the existing pacman databases. If the system needs an update, do a normal full Arch upgrade first. Avoid refreshing databases alone.

```bash
sudo pacman -S --needed git python uv gcc make diffutils libglvnd fontconfig \
  glib2 dbus wayland libxkbcommon-x11 xcb-util-cursor xcb-util-keysyms \
  xcb-util-wm xdg-utils
node --version || sudo pacman -S --needed nodejs-lts-krypton
```

The second command keeps an existing Node installation. Node 24 LTS is the reference for the regression suite. Use your existing version manager if you have another Node package. The application uses Python 3.12 in an isolated environment created by uv. Leave Arch's system Python in place.

```bash
git clone --single-branch --branch prototype/2-v2-pump-handler https://github.com/UCL-PEAR-Group/PEAR-Tool.git PEAR-V2
cd PEAR-V2
python3 pear.py setup
python3 pear.py run
```

In a later terminal, enter the checkout and use `python3 pear.py run`. No environment activation is required.

For an existing software checkout, close the app, confirm the branch and update it in place. Rebuild both C++ renderers before launching this version. If the Qt and workbook packages are already installed, use `python3 pear.py check` in place of `python3 pear.py setup` below.

```bash
cd ~/PEAR-V2
git status --short --branch
git pull --ff-only
python3 pear.py setup
python3 pear.py run
```

The standard setup includes the pump, both 3D drives and the linked XLSX sheet. On all platforms use **Drive** (Ctrl+6) to switch actuator. The pump export contains the five nominal pump components. To enable both STEP import and export, run `python3 pear.py setup --cad` in place of the standard setup. Open **Manufacture** (Ctrl+7) to import a model or use the current pump. See [machining plans](prototypes/v2/piston-pump/design/simulation/desktop/MANUFACTURING.md) for controls and limitations. The native grid works without an office package. Excel or LibreOffice Calc can edit the workbook. See the [desktop workflow](prototypes/v2/piston-pump/design/simulation/desktop/README.md) for sync and conflict handling.

For a Qt platform plugin error, check `python3 pear.py doctor` first. Use a graphical terminal in the desktop session. If the shell exports system Qt plugin paths, try a clean launch with `env -u QT_PLUGIN_PATH -u QML2_IMPORT_PATH python3 pear.py run`. To diagnose platform selection, try one of the following for that launch only.

```bash
# Native Wayland
QT_QPA_PLATFORM=wayland python3 pear.py run
# X11 or a running XWayland server
QT_QPA_PLATFORM=xcb python3 pear.py run
```

The Python wheel supplies Qt. System PySide6, Qt Creator, VTK and the external solvers are optional for this first workflow.

## Ubuntu

Use an x86-64 desktop. The package list targets 22.04, 24.04 and 26.04 LTS. Package and display checks are still needed on the target release. Install [Node 24 LTS](https://nodejs.org/en/download/archive/v24) if there is no suitable Node installation on PATH. On Ubuntu 24.04, `python3.12-venv` with the system Python is an alternative to pipx and uv.

```bash
sudo apt update
sudo apt install git build-essential diffutils python3 pipx libgl1 libegl1 \
  libx11-xcb1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 \
  libxcb-keysyms1 libxcb-randr0 libxcb-shape0 libxcb-sync1 libxcb-xfixes0 \
  libxcb-glx0 libwayland-client0 libwayland-cursor0 libwayland-egl1 xdg-utils
export PATH="$HOME/.local/bin:$PATH"
command -v uv || pipx install uv
node --version
git clone --single-branch --branch prototype/2-v2-pump-handler https://github.com/UCL-PEAR-Group/PEAR-Tool.git PEAR-V2
cd PEAR-V2
python3 pear.py setup
python3 pear.py run
```

If Node is missing, install it before setup. On WSL 2 with [WSLg](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gui-apps), follow this Ubuntu route inside the Linux home directory. Keep Linux and native Windows environments separate.

## Windows

Install [Git for Windows](https://git-scm.com/download/win), [Python 3.12 x64 with the Python launcher](https://www.python.org/downloads/windows/), [Node 24 LTS](https://nodejs.org/en/download/archive/v24) and [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) with **Desktop development with C++**, an x64 MSVC toolset and a Windows SDK.

Open **x64 Native Tools Command Prompt for VS** for setup and builds. Use a short, writable path. The clone setting for line endings is local to the new checkout.

```bat
cd /d "%USERPROFILE%"
git clone -c core.autocrlf=false --single-branch --branch prototype/2-v2-pump-handler https://github.com/UCL-PEAR-Group/PEAR-Tool.git PEAR-V2
cd PEAR-V2
py -3.12 pear.py setup
py -3.12 pear.py run
```

For STEP import, machining plans and export, use `py -3.12 pear.py setup --cad` in the developer prompt. After setup, `py -3.12 pear.py run` also works as the launch command from PowerShell in that directory. No Bash, Make, WSL or PowerShell activation script is required for the native build. If Windows denies symlink creation, the symlink-specific test is skipped. The byte-change test still runs. No administrator access is required for the test suite.

## Working in the checkout

Use `python3` on Linux or `py -3.12` on Windows before the following commands.

| Command | Action |
| --- | --- |
| `pear.py doctor` | Report Git status, tool paths, interpreter, Qt binding and display information. Missing optional solvers are expected. |
| `pear.py setup` | Create or reuse the simulation's Python 3.12 environment, install the pinned direct dependencies, rebuild and run the checks. |
| `pear.py check` | Rebuild and run the tests without installing packages. |
| `pear.py build` | Recompile the C++ kernels and assembly renderer after source changes. |
| `pear.py run` | Open the example. Select **Run simulation** to calculate a new cycle. |
| `pear.py run PATH` | Open a Study 30 JSON or run directory. With CAD installed, open a .step, .stp or PEAR-plan.json. Quote paths containing spaces. |
| `pear.py setup --cad` | Add optional CadQuery and VTK, then check STEP import, planning, save/reopen, meshes and both reversal poses. |
| `pear.py check --cad` | Repeat the extended tests after CAD dependencies are installed. |

The launcher keeps the environment in `prototypes/v2/piston-pump/design/simulation/.venv`. It never replaces an incompatible environment. A fresh setup writes the installed package versions and compiler information to the ignored simulation `build/` directory. Keep the first setup log for each machine.

**Acceptance.** Look for 18 reference cycles, 4,818 samples, 10 rejected inputs, a matching Study 30 export, three Python integration tests, QML lint, desktop tests covering both drives, camera gestures, the renderer, input grid, workbooks and GUI and a final verified example. The reference Mode II screw case uses 5 L/min at 70 bpm. Expect 14.281671 mm travel, 21.935317 mm BDC and 36.216989 mm TDC. The cap and rear ideal volumes are 71.787509 and 71.069634 mL. These are software regression values.

Run the GUI in a real desktop session after the offscreen checks. Test the file pickers, playback, monitor scaling and **Open run**. Default outputs live in `~/PEAR-results/desktop` under the user home directory. Preserve each run unchanged and keep private bench and supplier data outside Git.

**Updating.** Check `git status --short --branch` and `git rev-parse HEAD` before development. Keep the software checkout on its own branch. Use `git fetch origin` to inspect updates. Do not integrate the research branch until the agreed merge point.

## References

- [Desktop operation](prototypes/v2/piston-pump/design/simulation/desktop/README.md) and [equation traceability](prototypes/v2/piston-pump/design/simulation/desktop/PLAN.md)
- [CAD and solver fixtures](prototypes/v2/piston-pump/design/simulation/README.md) for FreeCAD FEM, CalculiX and OpenFOAM
- [Arch pacman](https://man.archlinux.org/man/pacman.8.en), [uv on Arch](https://archlinux.org/packages/extra/x86_64/uv/) and [Node 24 on Arch](https://archlinux.org/packages/extra/x86_64/nodejs-lts-krypton/)
- [uv and Python versions](https://docs.astral.sh/uv/guides/install-python/), [Qt 6.8 Linux dependencies](https://doc.qt.io/qt-6.8/linux-requirements.html) and [MSVC developer shells](https://learn.microsoft.com/en-us/cpp/build/building-on-the-command-line)
