# Makes a web page from a list of prices
die "SUPPLIER_PASSWORD is not set\n" unless $ENV{SUPPLIER_PASSWORD};
print "<ul>\n";
while (<>) {
  chomp;
  my ($name, $price) = split /,/;
  print "<li>$name: $price pounds</li>\n";
}
print "</ul>\n";
