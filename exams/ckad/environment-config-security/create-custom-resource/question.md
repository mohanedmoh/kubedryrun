This cluster has a custom resource for the feeding times of a zoo. Its kind is `Feeding`.

1. Find out with `kubectl` which fields it has, and write the description of its field `spec.schedule` with all fields below it to the file `/opt/course/zoo/schedule.txt`.
2. Create a `Feeding` named `lions` in the namespace `zoo`. The animal `lion` gets the food `meat` at `14` o'clock every day.
