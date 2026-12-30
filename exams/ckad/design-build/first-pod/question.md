1. Create a namespace named `island`.
2. In this namespace, create a Pod named `hut` with the label `view=sea`.
   - Its container is named `roof`, uses the image `nginx:1.29-alpine` and declares the port `80`.
   - The container has an environment variable `TIDE` with the value `low`.

The Pod must be ready.
