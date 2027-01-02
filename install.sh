#!/bin/sh
# Downloads a release of kubedryrun into a folder, or updates a folder that it made before.
#
#   curl -fsSL https://raw.githubusercontent.com/mohanedmoh/kubedryrun/main/install.sh | sh
#   curl -fsSL ... | sh -s -- [--version <version>] [<folder>]
set -eu

repository=https://github.com/mohanedmoh/kubedryrun
marker=.installed-release # the version. Only a folder with this file is ever updated

say() { printf '%s\n' "$1"; }
stop() { printf '%s\n' "$1" >&2; exit 1; }
usage() { stop "Use it like this: sh -s -- [--version <version>] [<folder>]"; }
has() { command -v "$1" >/dev/null 2>&1; }

# A download that stands still ends after a minute
get() { curl -fsSL --connect-timeout 20 --speed-limit 1000 --speed-time 60 "$@"; }

fetch() { # <url> <file>
  if has curl; then get -o "$2" "$1"; else wget -q -T 60 -O "$2" "$1"; fi
}

# releases/latest redirects to the newest release. GitHub's API would say it too, but only a few times an hour
latest() {
  if has curl; then
    get -I -o /dev/null -w '%{url_effective}' "$repository/releases/latest"
  else
    wget -T 60 -S --spider "$repository/releases/latest" 2>&1
  fi | sed -n 's|.*/releases/tag/\([A-Za-z0-9._-]*\).*|\1|p' | head -n 1
}

# as it can be typed into a shell
quoted() {
  case $1 in
    *[!A-Za-z0-9_./-]*) printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")" ;;
    *) printf '%s' "$1" ;;
  esac
}

next_step() {
  has docker || say "kubedryrun needs Docker, which is not on this machine. Get it from https://docs.docker.com/get-docker/"
  say "Next:  cd $(quoted "$1") && ./dryrun exam ckad"
}

# The old folder stays, with whatever was added or changed in it. Only the results move
replace() { # <folder> <its version> <folder with the new version>
  kept=$1.old-$2 number=2
  while [ -e "$kept" ] || [ -L "$kept" ]; do
    kept=$1.old-$2-$number number=$((number + 1))
  done
  trap '' INT TERM HUP # these steps belong together
  mv "$1" "$kept"
  mv "$3" "$1" || { mv "$kept" "$1"; stop "The new version could not be put into $1. Nothing was changed."; }
  [ ! -e "$kept/.kubedryrun" ] || mv "$kept/.kubedryrun" "$1/.kubedryrun" ||
    stop "The new version is in $1, but your results could not be moved. They are still in $kept/.kubedryrun"

  say "Your results are in the new version. The old folder is now $kept, and you can delete it."
  say "If you added or changed something there, for example in exams/, copy it over first."
  for question in "$kept"/exams/*/*/*/; do
    question=${question#"$kept"/}
    [ ! -d "$kept/$question" ] || [ -d "$1/$question" ] || say "  only in the old folder: ${question%/}"
  done
}

install_kubedryrun() {
  version='' folder=''
  while [ $# -gt 0 ]; do
    case $1 in
      --version) [ $# -gt 1 ] || usage; version=$2; shift ;;
      -* | '') usage ;;
      *) [ -z "$folder" ] || usage; folder=$1 ;;
    esac
    shift
  done
  case $version in
    *[!A-Za-z0-9._-]*) stop "'$version' is not a version. The releases are at $repository/releases" ;;
    [0-9]*) version=v$version ;;
  esac
  if [ -z "$folder" ]; then
    [ ! -f "$marker" ] ||
      stop "You are inside a kubedryrun folder. To update it, run cd .. first, and name the folder if it is not 'kubedryrun'."
    folder=kubedryrun
  fi
  while case $folder in ?*/) true ;; *) false ;; esac; do folder=${folder%/}; done
  case /$folder in */. | */..) stop "Name the folder itself, not '$folder'." ;; esac
  has curl || has wget || stop "This needs curl or wget."
  has tar || stop "This needs tar."

  installed=''
  if [ -e "$folder" ] || [ -L "$folder" ]; then
    [ ! -L "$folder" ] || stop "$folder is a link. Name the folder that it points to."
    [ ! -e "$folder/.git" ] ||
      stop "$folder is a git clone, so it is left as it is. To update it: cd $(quoted "$folder") && git pull"
    [ -f "$folder/$marker" ] ||
      stop "$folder exists, and this script did not make it. Name another folder: sh -s -- <folder>"
    installed=$(head -n 1 "$folder/$marker" | sed 's/[^A-Za-z0-9._-]//g')
    installed=${installed:-unknown}
  fi

  if [ -z "$version" ]; then
    version=$(latest)
    [ -n "$version" ] || stop "The latest release could not be found at $repository/releases. Nothing was changed."
  fi
  if [ "$installed" = "$version" ]; then
    say "$folder is already at $version."
    next_step "$folder"
    return
  fi
  if [ -n "$installed" ] && has docker && [ -n "$(docker ps -q --filter 'name=^kubedryrun-engine$' 2>/dev/null)" ]; then
    stop "kubedryrun is running. Finish it first, for example with Ctrl+C, and then run this again."
  fi

  # Everything is prepared next to the folder, so that a download or a disk that fails changes nothing
  case $folder in */*) parent=${folder%/*} ;; *) parent=. ;; esac
  mkdir -p "${parent:-/}"
  # Its name has no dot at the front, because the curl snap of Ubuntu may not write into hidden folders
  work=$(mktemp -d "$parent/kubedryrun-install.XXXXXX")
  trap 'rm -rf "$work"' EXIT
  trap 'exit 1' INT TERM HUP
  say "Downloading kubedryrun $version ..."
  fetch "$repository/archive/refs/tags/$version.tar.gz" "$work/source.tar.gz" ||
    stop "$version could not be downloaded. The releases are at $repository/releases. Nothing was changed."
  mkdir "$work/source"
  tar -xzf "$work/source.tar.gz" -C "$work/source" ||
    stop "The download could not be unpacked. Is the disk full? Nothing was changed."
  set -- "$work/source"/*
  [ -f "$1/dryrun" ] && [ -f "$1/versions.env" ] || stop "The download is not kubedryrun. Nothing was changed."
  printf '%s\n' "$version" > "$1/$marker"

  if [ -n "$installed" ]; then
    replace "$folder" "$installed" "$1"
  else
    mv "$1" "$folder"
  fi
  say "kubedryrun $version is in $folder."
  next_step "$folder"
}

# The last line, so that a script that arrives only in part does nothing
install_kubedryrun "$@"
