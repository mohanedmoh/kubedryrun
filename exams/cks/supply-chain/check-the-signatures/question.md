The build signs the manifest of every release of the program `gavel`. In the folder `/opt/course/courthouse` there are the manifests of five releases, their signatures (`*.sig`), and the public key of the build, `build.pub`. Not all of the files come from the build.

This command checks a signature:

```
openssl dgst -sha256 -verify <public key> -signature <signature> <file>
```

1. Write the names of all manifests that do not have a right signature into the file `/opt/course/courthouse/refused.txt`, one in each line.
2. Apply the manifest of the newest release that the build has signed. Its Pod must be ready.
