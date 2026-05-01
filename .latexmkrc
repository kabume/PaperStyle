use strict;
use warnings;

use Cwd qw(abs_path getcwd);
use File::Basename qw(dirname);
use File::Spec;

$pdf_mode = 1;
$recorder = 1;
$max_repeat = 5;

my $repo_root = abs_path(dirname(__FILE__));
my $cwd = abs_path(getcwd());
my $template_dir = File::Spec->catdir(
  $repo_root,
  'data',
  'targets',
  'nature_family_optics',
  'normative',
  'sn-article-template'
);
my $template_bst_dir = File::Spec->catdir($template_dir, 'bst');
my $cwd_bst_dir = File::Spec->catdir($cwd, 'bst');

sub prepend_kpathsea {
  my ($var, @paths) = @_;
  my @existing = defined $ENV{$var} && length $ENV{$var} ? split(/:/, $ENV{$var}) : ();
  my %seen;
  my @ordered;

  for my $path (@paths, @existing) {
    next if !defined $path;
    next if $seen{$path}++;
    push @ordered, $path;
  }

  $ENV{$var} = join(':', @ordered);
}

# Keep an empty element so kpathsea still falls back to its default search path.
prepend_kpathsea('TEXINPUTS', $cwd, $template_dir, '');
prepend_kpathsea('BIBINPUTS', $cwd, $template_dir, '');
prepend_kpathsea('BSTINPUTS', $cwd, $cwd_bst_dir, $template_bst_dir, '');
