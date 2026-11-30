use strict;
use warnings;
my ($key, $id, $nic) = splice @ARGV, 0, 3;
my $udev = decode_json(<>);
my @disks = grep { ($_->{$key} // "") eq $id } values %{$udev->{disks}};
my @nics = grep { ($udev->{nics}{$_}{ID_NET_NAME_MAC} // "") eq $nic } keys %{$udev->{nics}};
die "Expected exactly one boot disk and one NIC\n" unless @disks == 1 && @nics == 1;
die "Unexpected disk path or NIC name\n"
    unless $disks[0]{DEVNAME} =~ m{\A/dev/[a-zA-Z0-9_-]+\z}
    && $nics[0] =~ /\A[a-zA-Z0-9_.-]+\z/;
print "$disks[0]{DEVNAME} $nics[0]\n";
