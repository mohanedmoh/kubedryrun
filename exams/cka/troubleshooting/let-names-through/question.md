In the namespace `aviary`, the Pod of the Deployment `feeder` reads from the Service `seeds`. Since somebody created the NetworkPolicy `feeder`, that fails: `wget http://seeds` in this Pod says `bad address`.

Find out what the policy forgets, and repair it. The Pod of `feeder` must get an answer from `http://seeds` again. It still must not reach anything else in the namespace, for example the Service `water`.
