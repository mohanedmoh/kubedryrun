The Deployment `seal` in the namespace `notary` names its images by tag. Whoever controls the registry can move a tag to another image, and nobody here would notice.

Change the Deployment: every container and every init container names the image that it uses now by its digest, in the form `<name>@sha256:<digest>`.

The Pod must be ready afterwards. The host has no other images than those that run on it now, so a wrong digest does not work.
