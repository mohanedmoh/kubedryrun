opens() { curl -s --max-time 2 "http://seaside.localhost$1"; }
rooms() {
  field ingress/seaside '{.spec.ingressClassName}' nginx
  prints 'welcome to the rooms' opens /rooms/
  prints 'prices of the rooms' opens /rooms/prices.html
}
boats() {
  field ingress/seaside '{.spec.ingressClassName}' nginx
  prints 'welcome to the boats' opens /boats/
  prints 'prices of the boats' opens /boats/prices.html
}

check 2 "/rooms and everything below it leads to the rooms" rooms
check 2 "/boats and everything below it leads to the boats" boats
