In the namespace `refinery`, the Pod `engineer` gets an answer from the Service `tanks`, but none from the new Service `pumps`. The Pod behind `pumps` is ready, and it answers when you use its own address. Every Service that anybody creates in this cluster now has the same problem.

1. Write the name of the component that does not do its work to the file `/opt/course/refinery/component.txt`.
2. Repair it on all nodes. `kubectl -n refinery exec engineer -- wget -qO- http://pumps` must get an answer.

Do not change anything in the namespace `refinery`.
