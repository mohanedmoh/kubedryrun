The folder `/opt/course/campsite/tents` contains a Helm chart.

1. Write the default values of the chart to the file `/opt/course/campsite/values.yaml`.
2. Install the chart in the namespace `campsite` as a release named `summer`. It has `2` replicas, and its `season` is `summer 2027`. All other values stay as they are.
3. Somebody stopped the installation of another release in this namespace halfway. Find it, and remove it with all its objects.
