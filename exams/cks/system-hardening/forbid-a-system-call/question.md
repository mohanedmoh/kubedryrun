The program in the Pod `packer` in the namespace `armoury` puts files into folders. It must not make folders of its own any more, whoever is logged in to the container.

1. Write a seccomp profile that allows all system calls, except `mkdir` and `mkdirat`. These two must fail with an error. Put it where the kubelet of this host looks for profiles, under the name `armoury/no-folders.json`.
2. Let the Pod `packer` use this profile. You find its manifest in the file `/opt/course/armoury/packer.yaml`.

The Pod must be ready in the end, and still be able to write files to `/tmp`.
