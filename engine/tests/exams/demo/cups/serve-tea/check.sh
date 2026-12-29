check 2 "The Pod cup is ready" ready pod/cup
check 3 "It runs the command from the question" field pod/cup '{.spec.containers[0].command}' '["sleep","3600"]'
