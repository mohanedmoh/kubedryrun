The Deployment `anvil` in the namespace `smithy` has two containers. Somebody who breaks into one of them can change every file there, also the programs and their settings.

Change the Deployment:

1. The root filesystem of both containers is read-only.
2. Both programs work as before, and the web page of the Service `anvil` still answers. What a program has to write while it runs goes to an `emptyDir` volume. The container `web` needs the directories `/var/cache/nginx` and `/run` for this, and the container `clock` needs `/data`. No other directory can be written to.

Keep the images and the commands.
