Someone found a serious flaw in the software package `pcre`. The newer package `pcre2` does not have it. One of the three Deployments in the namespace `warehouse` uses an image with this package.

The images of the Deployments are also in the folder `/opt/course/warehouse`, as `front.tar`, `manual.tar` and `store.tar`. The tool `bom` is on the host.

1. Find out which image has the package `pcre`. Save the list of its contents (SBOM) as SPDX in JSON in the file `/opt/course/warehouse/sbom.json`.
2. Write the version of this package into the file `/opt/course/warehouse/version.txt`.
3. Scale the Deployment that uses the image to `0`. The other two go on running.
