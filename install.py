#!/usr/bin/env python3
import shutil
import sys
import subprocess as sb 
from pathlib import Path

home = str(Path.home()) + "/"

class PackageManager():
    name: str
    aliases: dict[str, str] = {}

    def exists(self) -> bool:
        return shutil.which(self.name) is not None

    def run(self, command: list[str]) -> bool:
        result = sb.run(command)
        return result.returncode == 0

    def resolve(self, package: str) -> str:
        return self.aliases.get(package, package)

    def has_package(self, package: str) -> bool:
        return True

    def install(self, package: str) -> bool:
        raise NotImplementedError

    def is_installed(self, package: str) -> bool:
        raise NotImplementedError



class Pacman(PackageManager):
    name = "pacman"

    def install(self, package: str) -> bool:
        return self.run(["sudo", "pacman", "-S", "--noconfirm", "--needed", package])

    def is_installed(self, package: str) -> bool:
        return self.run(["pacman", "-Q", package])


class Xbps(PackageManager):
    name = "xbps-install"

    def install(self, package: str) -> bool:
        return self.run(["sudo", "xbps-install", "-Sy", package])

    def is_installed(self, package: str) -> bool:
        return self.run(["xbps-query", "-p", "pkgver", package])


class Apt(PackageManager):
    name = "apt-get"
    aliases = {"python": "python3"}
    updated: bool = False

    def _update(self) -> bool:
        if not self.updated:
            if not self.run(["sudo", "apt-get", "update"]):
                return False
            self.updated = True
        return True

    def has_package(self, package: str) -> bool:
        if not self._update():
            return False
        result = sb.run(["apt-cache", "show", package], stdout=sb.DEVNULL, stderr=sb.DEVNULL)
        return result.returncode == 0

    def install(self, package: str) -> bool:
        if not self._update():
            return False
        return self.run(["sudo", "apt-get", "install", "-y", package])

    def is_installed(self, package: str) -> bool:
        result = sb.run(
            ["dpkg-query", "-W", "-f=${Status}", package],
            stdout=sb.PIPE,
            stderr=sb.DEVNULL,
            text=True,
        )
        return result.returncode == 0 and "install ok installed" in result.stdout


def find_manager() -> PackageManager:
    managers = [Xbps(), Pacman(), Apt()]

    for manager in managers:
        if manager.exists():
            return manager

    print("Package Manager not found")
    sys.exit(1)


def download_package() -> None:
    packages = ["neovim", "lldb", "python", "gcc", "clang", "ruff", "zathura", "zathura-pdf-poppler", "alacritty", "typst", "pyright", "tinymist", "lua-language-server"]
    pm = find_manager()
    print(f"Manager is {pm.name}")
    skipped: list[str] = []

    for raw_pkg in packages:
        pkg = pm.resolve(raw_pkg)
        if not pm.has_package(pkg):
            print(f"Package {pkg} is not available in {pm.name}, skipping")
            skipped.append(pkg)
            continue
        if not pm.is_installed(pkg) and not pm.install(pkg):
            print(f"Failed to install package: {pkg}")
            sys.exit(1)

    for raw_pkg in packages:
        pkg = pm.resolve(raw_pkg)
        if pkg not in skipped and pm.is_installed(pkg):
            print(f"Package: {pkg} exists")

    if skipped:
        print(f"Skipped unavailable packages (install manually): {', '.join(skipped)}")


def findNeovim() -> str:
    while True:
        stow = Path(home + ".dotfiles")
        userdir = sb.check_output(["ls", home + ".config"], text=True)
        if stow.is_dir():
            stowdir = sb.check_output(["ls", home + ".dotfiles/.config"], text=True)
            if "nvim" in stowdir.splitlines():
                nvimdir = str(stow) + "/.config/nvim"
                print(f"Nvim directory was found at {nvimdir}")
                return nvimdir
        if "nvim" in userdir.splitlines():
            nvimdir = home + ".config/nvim"
            print(f"Nvim directory was found at {nvimdir}")
            return nvimdir
        
        print("Nvim directory was NOT found")
        answer = input("Want to make new directory? [Y/n] ").strip().lower()
        match answer:
            case "y"|"":
                if stow.is_dir():
                    result = sb.run(["mkdir", "-p", home + ".dotfiles/.config/nvim"])
                    if result.returncode == 0:
                        print("Created!")
                    else:
                        print("Failed to create directory")
                        sys.exit(1)
                else:
                    result = sb.run(["mkdir", "-p", home + ".config/nvim"])
                    if result.returncode == 0:
                        print("Created!")
                    else:
                        print("Failed to create directory")
                        sys.exit(1)
            case "n":
                print("Aborted!")
                sys.exit()
            case _:
                print("Command is not recognized")
                continue
                
    return nvimdir    


def download() -> None:
    download_package()
    ndir = findNeovim()

    result = sb.run(["git", "fetch"])
    if result.returncode != 0:
        print("Git fetch failed")
        sys.exit(1)
    output = sb.check_output(["git", "status"], text=True)

    if "Your branch is behind" in output:
        print("Update")
        result = sb.run(["git", "pull"])
        if result.returncode != 0:
            print("Git pull failed")
            sys.exit(1)
    else:
        print("Nothing to update!")

    gdir = sb.check_output(["pwd"], text=True).strip()

    result = sb.run(["cp", "-r", gdir + "/config/.", ndir])
    if result.returncode == 0:
        print("Config copied successfully")
        print("Good luck with Pupamupa")
    else:
        print("Copy failed")
        sys.exit(1)


def main() -> None:
    download()


if __name__ == "__main__":
    main()
