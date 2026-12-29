kubectl -n pouring get secret can -o jsonpath='{.data.litres}' | base64 -d > /opt/course/pouring/litres.txt
