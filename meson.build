project('epiphany', 'c',
  license: 'GPL3+',
  version: '51.2',
  meson_version: '>= 1.3',
  default_options: ['c_std=gnu23,gnu2x',
                    'warning_level=2']
)

gnome = import('gnome')
i18n = import('i18n')
fs = import('fs')

# Do not read the build machine's distribution when cross-compiling.
distributor_name = 'GNOME Web'
if host_machine.system() == 'darwin'
  distributor_name = 'macOS'
elif host_machine.system() == 'linux' and not meson.is_cross_build()
  if fs.is_file('/etc/os-release')
    foreach line : fs.read('/etc/os-release').split('\n')
      if line.startswith('NAME=')
        distributor_name = line.substring(5).strip().strip('"')
        break
      endif
    endforeach
  endif
endif

prefix = get_option('prefix')
datadir = join_paths(prefix, get_option('datadir'))
desktopdir = join_paths(datadir, 'applications')
libdir = join_paths(prefix, get_option('libdir'))
libexecdir = join_paths(prefix, get_option('libexecdir'))
liblocaledir = join_paths(prefix, libdir, 'locale')
localedir = join_paths(prefix, get_option('localedir'))
pkgdatadir = join_paths(datadir, 'epiphany')
pkglibdir = join_paths(libdir, 'epiphany')
pkglibexecdir = join_paths(libexecdir, 'epiphany')
servicedir = join_paths(datadir, 'dbus-1', 'services')
webprocessextensionsdir = join_paths(pkglibdir, 'web-process-extensions')

iso_codes_dep = dependency('iso-codes', version: '>= 0.35', method: 'pkg-config')
iso_codes_prefix = iso_codes_dep.get_variable(pkgconfig: 'prefix')

profile = get_option('profile')
application_id = 'org.gnome.Epiphany'

if profile != ''
  application_id = 'org.gnome.Epiphany.' + profile
endif

conf = configuration_data()
conf.set_quoted('APPLICATION_ID', application_id)
conf.set_quoted('BUILD_ROOT', meson.project_build_root())
developer_mode = get_option('developer_mode')
conf.set10('DEVELOPER_MODE', developer_mode)
conf.set_quoted('DISTRIBUTOR_NAME', distributor_name)
conf.set_quoted('EPHY_WEB_PROCESS_EXTENSIONS_DIR', webprocessextensionsdir)
conf.set_quoted('GETTEXT_PACKAGE', meson.project_name())
conf.set_quoted('ISO_CODES_PREFIX', iso_codes_prefix)
conf.set_quoted('LIBLOCALEDIR', liblocaledir)
conf.set_quoted('LOCALEDIR', localedir)
conf.set_quoted('PKGLIBEXECDIR', pkglibexecdir)
conf.set_quoted('PROFILE', profile)
conf.set_quoted('SOURCE_ROOT', meson.project_source_root())
tech_preview = get_option('tech_preview')
conf.set10('TECH_PREVIEW', tech_preview)
conf.set10('CANARY', profile == 'Canary')
conf.set_quoted('G_LOG_DOMAIN', 'epiphany')

# Ruffle is a target runtime program, not a build-time compiler.
# Auto keeps local SWF support available for installations made after build.
# Explicit enable checks the executable in native builds; cross builds must
# supply it on the target. Never capture the build host's executable path.
ruffle_option = get_option('ruffle')
if ruffle_option.enabled() and not meson.is_cross_build()
  find_program('ruffle', 'ruffle_desktop', required: true)
endif
conf.set10('HAVE_RUFFLE', ruffle_option.allowed())

ruffle_web_option = get_option('ruffle-web')
ruffle_web_dir = get_option('ruffle-web-dir')
have_ruffle_web = ruffle_web_option.allowed() and ruffle_web_dir != ''
if ruffle_web_option.enabled() and not have_ruffle_web
  error('Ruffle Web requires -Druffle-web-dir=/absolute/path/to/selfhosted-release')
endif
if have_ruffle_web
  if not fs.is_absolute(ruffle_web_dir) or not fs.is_file(ruffle_web_dir / 'ruffle.js')
    error('Ruffle Web requires a complete extracted self-hosted release')
  endif
endif
conf.set10('HAVE_RUFFLE_WEB', have_ruffle_web)

# PHP is a target-side developer tool, never a browser scripting backend.
php_diagnostics = get_option('php-diagnostics')
if php_diagnostics.enabled() and not meson.is_cross_build()
  find_program('php', native: true, required: true)
endif
conf.set_quoted('RUFFLE_WEB_RESOURCE', pkgdatadir / 'ruffle-web.gresource')

version_array = meson.project_version().split('.')
conf.set('EPHY_MAJOR_VERSION', version_array[0].to_int())
if version_array[1] in ['alpha', 'beta', 'rc']
  conf.set('EPHY_MINOR_VERSION', 0)
else
  conf.set('EPHY_MINOR_VERSION', version_array[1].to_int())
endif
conf.set('EPHY_MICRO_VERSION', 0)

conf.set_quoted('EPHY_VERSION', meson.project_version())
conf.set_quoted('VERSION', '@VCS_TAG@')

glib_requirement = '>= 2.84.0'
gtk_requirement = '>= 4.21.0'
libadwaita_requirement = '>= 1.8.alpha'
nettle_requirement = '>= 3.4'
webkitgtk_requirement = '>= 2.53.90'

conf.set('GLIB_VERSION_MIN_REQUIRED', 'GLIB_VERSION_2_84')
conf.set('GLIB_VERSION_MAX_ALLOWED', 'GLIB_VERSION_2_84')
conf.set('GDK_VERSION_MIN_REQUIRED', 'GDK_VERSION_4_22')
conf.set('GDK_VERSION_MAX_ALLOWED', 'GDK_VERSION_4_22')
conf.set('ADW_VERSION_MIN_REQUIRED', 'ADW_VERSION_1_8')
conf.set('ADW_VERSION_MAX_ALLOWED', 'ADW_VERSION_1_8')

cairo_dep = dependency('cairo', version: '>= 1.2')
gck_dep = dependency('gck-2')
gcr_dep = dependency('gcr-4', version: '>= 3.9.0')
gdk_pixbuf_dep = dependency('gdk-pixbuf-2.0', version: '>= 2.36.5')
gio_dep = dependency('gio-2.0', version: glib_requirement)
gio_unix_dep = dependency('gio-unix-2.0', version: glib_requirement)
glib_dep = dependency('glib-2.0', version: glib_requirement)
granite_dep = dependency('granite-7', version: '>= 7.2.0', required: get_option('granite'))
gsettings_desktop_schemas = dependency('gsettings-desktop-schemas')
gstreamer_dep = dependency('gstreamer-1.0')
gtk_dep = dependency('gtk4', version: gtk_requirement)
json_glib_dep = dependency('json-glib-1.0', version: '>= 1.6')
cc = meson.get_compiler('c')

# Keep WebKit/libsoup responsible for web traffic. libcurl is an optional
# backend for separately controlled legacy protocol handlers.
legacy_curl_dep = dependency('libcurl', version: '>= 7.85.0',
  required: get_option('legacy-curl'))
conf.set10('HAVE_LEGACY_CURL', legacy_curl_dep.found())
message('Legacy protocol libcurl backend: ' + (legacy_curl_dep.found() ? 'available' : 'disabled or unavailable'))

# Optional repository backend. Never use it for ordinary HTTP navigation.
legacy_git_dep = dependency('libgit2', version: '>= 1.8.0',
  required: get_option('legacy-git'))
conf.set10('HAVE_LEGACY_GIT', legacy_git_dep.found())
message('Git repository libgit2 backend: ' + (legacy_git_dep.found() ? 'available' : 'disabled or unavailable'))

# Keep package metadata first, including Homebrew's keg-only libarchive.
libarchive_dep = dependency('libarchive', required: false)
if not libarchive_dep.found() and host_machine.system() == 'darwin'
  # The macOS SDK can provide libarchive without a pkg-config file.
  libarchive_dep = cc.find_library('archive', required: false)
endif
if not libarchive_dep.found()
  error('libarchive is required to read ZIP/XPI browser extensions')
endif

# Compile and link against the actual API used by ephy-web-extension.c.
# Do not execute the probe; it must also work for cross builds.
libarchive_test = '''
#include <archive.h>
#include <archive_entry.h>

int main(void)
{
  struct archive *reader = archive_read_new();
  struct archive_entry *entry = 0;
  char buffer[1];

  archive_read_support_format_zip(reader);
  archive_read_open_filename(reader, "", 10240);
  archive_read_next_header(reader, &entry);
  archive_entry_size(entry);
  archive_entry_pathname(entry);
  archive_read_data(reader, buffer, sizeof(buffer));
  archive_error_string(reader);
  return archive_read_free(reader);
}
'''
if not cc.links(libarchive_test, dependencies: libarchive_dep,
                args: cc.get_supported_arguments('-Werror=implicit-function-declaration'),
                name: 'libarchive ZIP/XPI reader API')
  error('libarchive headers and library must provide the ZIP/XPI reader API; check the target architecture and dependency search paths')
endif
libadwaita_dep = dependency('libadwaita-1', version: libadwaita_requirement)
libsecret_dep = dependency('libsecret-1', version: '>= 0.19.0')
libsoup_dep = dependency('libsoup-3.0', version: '>= 2.99.4')
libxml_dep = dependency('libxml-2.0', version: '>= 2.6.12')
# Hogweed and Nettle are built from the same source release.
nettle_dep = dependency('nettle', version: nettle_requirement, method: 'pkg-config')
hogweed_dep = dependency('hogweed', version: nettle_requirement, method: 'pkg-config')
if not hogweed_dep.version().version_compare('==' + nettle_dep.version())
  error('Hogweed and Nettle must come from the same release; check pkg-config search paths')
endif
# XDG portals require a desktop portal service, not just the client library.
have_xdg_portal = host_machine.system() != 'darwin'
conf.set10('HAVE_XDG_PORTAL', have_xdg_portal)
objc_arc_option = get_option('objc-arc')
objcpp_arc_option = get_option('objcpp-arc')
have_objc_arc = false
have_objcpp_arc = false
have_objcpp = false
if have_xdg_portal
  if objc_arc_option.enabled() or objcpp_arc_option.enabled()
    error('Objective-C/Objective-C++ ARC requires the native Darwin backend')
  endif
  desktop_dep = dependency('libportal-gtk4', version: '>= 0.6')
else
  add_languages('objc', native: false, required: true)
  desktop_dep = dependency('appleframeworks', modules: ['AppKit', 'Foundation'])

  # Enable ARC only when the target compiler and Objective-C runtime support it.
  # A compile/link probe also detects drivers that silently ignore the flag.
  objc = meson.get_compiler('objc', native: false)
  objc_arc_test = '''
#ifndef __has_feature
#define __has_feature(x) 0
#endif
#if !__has_feature(objc_arc)
#error Objective-C ARC is not enabled
#endif
#import <Foundation/Foundation.h>

int main(void)
{
  @autoreleasepool {
    NSObject *object = [[NSObject alloc] init];
    return object == nil;
  }
}
'''
  if objc_arc_option.allowed()
    have_objc_arc = objc.links(objc_arc_test, args: ['-fobjc-arc'],
                             dependencies: desktop_dep,
                             name: 'Objective-C automatic reference counting')
  endif
  if have_objc_arc
    add_project_arguments('-fobjc-arc', language: 'objc', native: false)
  elif objc_arc_option.enabled()
    error('Objective-C ARC was required but the target compiler/runtime probe failed')
  elif objc_arc_option.disabled() and objc.has_argument('-fno-objc-arc')
    add_project_arguments('-fno-objc-arc', language: 'objc', native: false)
  endif
  objc_warning_flags = objc.get_supported_arguments([
    '-Werror=implicit-function-declaration',
    '-Wno-unused-parameter',
    '-Wno-missing-field-initializers',
  ])
  add_project_arguments(objc_warning_flags, language: 'objc', native: false)

  # .mm files use a separate frontend and runtime mode from .m files.
  # Do not require a C++ compiler on otherwise C/Objective-C-only builds.
  have_objcpp = add_languages('objcpp', native: false, required: objcpp_arc_option.enabled())
  if have_objcpp
    objcpp = meson.get_compiler('objcpp', native: false)
    objcpp_arc_test = '''
#ifndef __cplusplus
#error Objective-C++ frontend is required
#endif
#ifndef __has_feature
#define __has_feature(x) 0
#endif
#if !__has_feature(objc_arc)
#error Objective-C++ ARC is not enabled
#endif
#import <Foundation/Foundation.h>

struct Owner {
  NSObject *object;
};

int main()
{
  @autoreleasepool {
    Owner owner { [[NSObject alloc] init] };
    return owner.object == nil;
  }
}
'''
    if objcpp_arc_option.allowed()
      have_objcpp_arc = objcpp.links(objcpp_arc_test, args: ['-fobjc-arc'],
                                    dependencies: desktop_dep,
                                    name: 'Objective-C++ automatic reference counting')
    endif
    if have_objcpp_arc
      add_project_arguments('-fobjc-arc', language: 'objcpp', native: false)
    elif objcpp_arc_option.enabled()
      error('Objective-C++ ARC was required but the target compiler/runtime probe failed')
    elif objcpp_arc_option.disabled() and objcpp.has_argument('-fno-objc-arc')
      add_project_arguments('-fno-objc-arc', language: 'objcpp', native: false)
    endif
  endif
endif
conf.set10('EPHY_OBJC_ARC', have_objc_arc)
conf.set10('EPHY_OBJCPP_ARC', have_objcpp_arc)
# Password generation needs a cryptographic RNG, not Linux password policy.
use_native_password_generator = host_machine.system() == 'darwin'
conf.set10('USE_NATIVE_PASSWORD_GENERATOR', use_native_password_generator)
if use_native_password_generator
  password_generator_dep = dependency('appleframeworks', modules: ['Security'])
else
  password_generator_dep = dependency('pwquality')
endif
sqlite3_dep = dependency('sqlite3', version: '>= 3.22')
webkitgtk_dep = dependency('webkitgtk-6.0', version: webkitgtk_requirement, method: 'pkg-config')
webkitgtk_web_extension_dep = dependency('webkitgtk-web-process-extension-6.0', version: webkitgtk_requirement, method: 'pkg-config')

# Both interfaces must come from the same WebKitGTK installation.
webkit_prefix = webkitgtk_dep.get_variable(pkgconfig: 'prefix')
webkit_extension_prefix = webkitgtk_web_extension_dep.get_variable(pkgconfig: 'prefix')
if webkit_prefix != webkit_extension_prefix or webkitgtk_dep.version() != webkitgtk_web_extension_dep.version()
  error('WebKitGTK and its web process extension must come from the same installation and version')
endif

# A requested fork installation must not silently fall back to system WebKitGTK.
webkit_fork_prefix = get_option('webkit-fork-prefix')
if webkit_fork_prefix != ''
  if not fs.is_absolute(webkit_fork_prefix)
    error('webkit-fork-prefix must be an absolute WebKitGTK installation prefix')
  endif
  if webkit_prefix != webkit_fork_prefix
    error('Requested WebKitGTK prefix @0@, but pkg-config selected @1@; check pkg_config_path and use a fresh build directory'.format(webkit_fork_prefix, webkit_prefix))
  endif
endif
message('WebKitGTK installation: ' + webkit_prefix)

if granite_dep.found()
  conf.set('USE_GRANITE', 1)
endif

webkit_revision = webkitgtk_dep.get_variable(pkgconfig: 'revision', default_value: '')
if webkit_revision == 'tarball'
  webkit_revision = ''
elif webkit_revision != ''
  template = ' (@0@)'
  webkit_revision = template.format(webkit_revision)
endif
conf.set_quoted('WEBKIT_REVISION', webkit_revision)

config_h = declare_dependency(
  sources: vcs_tag(
    input: configure_file(
      output: 'config.h.in',
      configuration: conf
    ),
    output: 'config.h'
  )
)

# Read the installed Nettle configuration before including bignum.h,
# which itself may require the external GMP headers.
nettle_deps = [hogweed_dep, nettle_dep]
mini_gmp = cc.get_define('NETTLE_USE_MINI_GMP',
  prefix: '#include <nettle/version.h>',
  dependencies: nettle_deps
)

if mini_gmp == '1'
  message('Hogweed uses mini-GMP; no external GMP library will be linked')
elif mini_gmp == '0'
  gmp_dep = dependency('gmp', method: 'pkg-config', required: false)
  if not gmp_dep.found()
    gmp_dep = cc.find_library('gmp', required: false)
  endif
  if not gmp_dep.found()
    error('Hogweed requires external GMP; install matching GMP headers and library')
  endif
  nettle_deps += [gmp_dep]
else
  error('Cannot determine Hogweed GMP configuration from nettle/version.h')
endif

# Validate the public-key and large-integer interfaces used by Sync.
# Compile and link only; this probe does not generate or use keys at runtime.
hogweed_test = '''
#include <nettle/version.h>
#include <nettle/bignum.h>
#include <nettle/rsa.h>
#include <nettle/ecc.h>
#include <nettle/ecc-curve.h>
#include <nettle/sha2.h>

int main(void)
{
  struct rsa_public_key public_key;
  struct rsa_private_key private_key;
  const struct ecc_curve *curve = nettle_get_secp_256r1();
  struct ecc_point point;
  struct ecc_scalar scalar;
  struct sha256_ctx hash;
  mpz_t value;

  rsa_public_key_init(&public_key);
  rsa_private_key_init(&private_key);
  mpz_init(value);
  mpz_set_ui(value, 65537);
  mpz_set(public_key.e, value);
  ecc_scalar_init(&scalar, curve);
  ecc_point_init(&point, curve);
  ecc_scalar_set(&scalar, value);
  ecc_point_mul_g(&point, &scalar);
  sha256_init(&hash);
  ecc_point_clear(&point);
  ecc_scalar_clear(&scalar);
  mpz_clear(value);
  rsa_private_key_clear(&private_key);
  rsa_public_key_clear(&public_key);
  return 0;
}
'''
if not cc.links(hogweed_test, dependencies: nettle_deps,
                args: cc.get_supported_arguments('-Werror=implicit-function-declaration'),
                name: 'Hogweed, Nettle and GMP Sync API')
  error('Cannot link Hogweed, Nettle and the configured GMP backend together; check headers, library versions and target architecture')
endif

sync_crypto_dep = declare_dependency(dependencies: nettle_deps)

m_dep = cc.find_library('m', required: false)

cflags = cc.get_supported_arguments(['-Werror=declaration-after-statement',
                                     '-Werror=implicit-function-declaration',
                                     '-Wno-cast-function-type',
                                     '-Wno-missing-field-initializers',
                                     '-Wno-unused-parameter'])
add_project_arguments(cflags,
                      language: 'c', native: false)

summary({
  'Objective-C ARC requested': objc_arc_option,
  'Objective-C ARC active': have_objc_arc,
  'Objective-C++ ARC requested': objcpp_arc_option,
  'Objective-C++ compiler available': have_objcpp,
  'Objective-C++ ARC active': have_objcpp_arc,
  'C project flags': cflags,
  'Developer mode': developer_mode,
  'Tech Preview': tech_preview,
  'Unit tests': get_option('unit_tests').allowed(),
  'Granite integration': granite_dep.found(),
  'Legacy libcurl': legacy_curl_dep.found(),
  'Legacy libgit2': legacy_git_dep.found(),
  'Ruffle Desktop support': ruffle_option.allowed(),
  'Ruffle Web support': have_ruffle_web,
  'PHP diagnostics installed': php_diagnostics.allowed(),
}, section: 'Effective GNOME Web configuration', bool_yn: true)

subdir('data')
subdir('help')
subdir('po')
subdir('third-party')
subdir('lib')
subdir('embed')
subdir('src')
subdir('tests')

gnome.post_install(
  gtk_update_icon_cache: true,
  glib_compile_schemas: true,
  update_desktop_database: true
)
