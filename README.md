# GNOME Web

GNOME Web (codename: Epiphany) is a GNOME web browser based on
[the WebKit rendering engine](https://webkit.org/). The codename means "a
usually sudden manifestation or perception of the essential nature or meaning of
something" ([Merriam-Webster](https://www.merriam-webster.com/dictionary/epiphany)).

Epiphany is opinionated.

## Download and Install

Epiphany is designed for Linux systems. The recommended way to install Epiphany
is via [Flatpak](https://www.flatpak.org/). You may:

 * [Download the latest stable version from Flathub](https://flathub.org/apps/details/org.gnome.Epiphany)
   (recommended).
 * [Download Epiphany Technology Preview](https://nightly.gnome.org/repo/appstream/org.gnome.Epiphany.Devel.flatpakref)
   if you are adventurous and want to help test tomorrow's Epiphany today. It
   is **not stable**.

 * Download Epiphany Canary if you are even more adventurous and want to help
   test the most recent development versions of WebKitGTK and Epiphany. This
   flavor of Epiphany is more likely to be **very unstable** because the code
   being built comes directly from WebKit's git main branch and Epiphany's git
   master branch. Epiphany Canary can be installed by executing the following
   flatpak command in a terminal:

   ```shell
   flatpak --user install https://nightly.gnome.org/repo/appstream/org.gnome.Epiphany.Canary.flatpakref
   ```

Epiphany is probably also available via your operating system's package manager,
but such packages are often outdated and insecure. Flatpak is the best
application distribution mechanism for Linux.

## Building from Source

### The Easy Way

The recommended way to build Epiphany locally is using the flatpak-builder
manifest with GNOME Builder. After installing Builder and launching it, you'll
see the Select a Project page. Select Open, then select the toplevel Epiphany
directory. Builder will detect the org.gnome.Epiphany.json flatpak-builder
manifest and you will be able to build the project in Builder. All required
dependencies will be provided by the manifest.

### Building Manually

Epiphany uses the [Meson build system](https://mesonbuild.com/) (1.3 or newer).
A compiler supporting GNU C23, or its GNU C2x draft spelling, is required.
Ruffle Desktop is an optional runtime dependency for explicitly opened local
Flash movies (.swf). Install a maintained release from https://ruffle.rs/downloads/
or, on macOS, use `brew install --cask ruffle`. The default
`-Druffle=auto` supports runtime discovery of ruffle or ruffle_desktop on PATH
(and the standard macOS application bundle). Use `-Druffle=enabled` to require
a discoverable executable at native configure time, or `-Druffle=disabled` to
disable integration. Cross builds resolve the executable only on the target.
Open File launches a separate player with noninteractive filesystem access
and external website opening denied. Ruffle's own networking behavior still
applies; this is not an OS sandbox or an offline guarantee. There is no
automatic playback of downloaded files.

Ruffle Web is a separate optional feature. Obtain and verify a maintained
self-hosted release from https://ruffle.rs/downloads/ and extract it locally.
Configure with `-Druffle-web=enabled -Druffle-web-dir=/absolute/path/to/release`.
Meson packages the supplied public JavaScript and Wasm assets without fetching
anything from the network. After installation, choose **Enable Flash on This
Page** from the main menu of a loaded HTTP(S) page. Ruffle's polyfill handles
legacy object/embed elements. The page's script and Wasm policies still apply;
some sites may prevent playback. The initial configuration requests no
autoplay, no Flash-to-page scripting and internal Flash networking mode.
This mode still permits network activity; Ruffle's 'none' mode is not yet
implemented. Page scripts can modify Ruffle configuration, so these are not
a separate security boundary. No browser credential bridge, CORS override for SWFs, or automatic
activation on navigation is provided. Desktop playback via Open File remains
independent. Reload the page to discard the injected player.

Legacy Channel Definition Format (CDF) documents can be opened locally using
the browser's Open File command. The read-only channel viewer supports nested
channels, titles, abstracts and HTTP(S) links. Relative links require an
absolute HTTP(S) SELF URL. It does not automatically fetch channel content,
load external DTDs, run embedded scripts or schedule subscriptions.

Historical JScript script declarations are covered by the Web view regression
suite in tests/legacy-web/jscript. The test checks the shared ECMAScript
behavior and legacy text/jscript media type; it does not emulate Microsoft
conditional compilation or Windows COM objects.

### PHP diagnostics

The optional local PHP syntax checker is installed as
`epiphany-php-lint` in Epiphany's private libexec directory.
It resolves PHP CLI from PATH at runtime. Use the following from the source tree:

```sh
sh src/developer/epiphany-php-lint /absolute/path/to/local/page.php
```

The tool requires a regular local file, reads the source through standard
input, and uses PHP's syntax-only mode without loading php.ini. It does not
run PHP application code, request a URL, or start a server. The diagnostic
uses the locally installed PHP version, which may differ from the server.
Syntax success does not establish correct runtime behavior. Only check
trusted local source with a maintained PHP interpreter.

Set `-Dphp-diagnostics=enabled` to require PHP on PATH at native configure
time, or `-Dphp-diagnostics=disabled` to omit the utility. The default
`auto` installs the optional tool even when PHP will be supplied later.
Cross builds resolve PHP on the target. Native syntax tests are registered
when PHP is available to the build machine.

For remote pages use Web Inspector (F12) to inspect the HTTP response and
generated document. PHP source and server-side stack traces require access
to the corresponding application source or authorized server logs.
For breakpoints and runtime inspection, configure Xdebug on a development
server with an appropriate debugger client; this utility is not a DBGp client.

### Proxy and PAC diagnostics

WebKitGTK and independent libsoup sessions normally use the default GIO
proxy resolver. Install a compatible glib-networking runtime with the
appropriate proxy backend and PAC evaluator for your platform. On macOS,
check that the resolver actually reads system proxy settings rather than
just environment variables.

Run `build/src/epiphany-proxy-check https://proxied.example.invalid/` to
inspect the resolver type and ordered routes without requesting the
destination. The resolver itself may retrieve a PAC file or perform DNS
lookups. Use non-sensitive test URLs. The tool suppresses user information
and raw resolver errors. A DIRECT result is not proof of successful PAC
evaluation. The diagnostic runs in a separate process and cannot prove
WebKit's sandboxed network process selects the same routes. See
tests/legacy-web/pac/README.md for a controlled fixture.

Firefox Sync requires matching Nettle and Hogweed releases. Meson checks the
installed GMP configuration and links a public-key API probe before building.
Normal GMP builds are preferred; mini-GMP is not ABI-compatible with them.
You can build
Epiphany the same way you would any software that uses Meson. For example:

```
$ mkdir build && cd build
$ meson ..
$ ninja
$ sudo ninja install
```

You will have to install several pkg-config dependencies. If you are missing a
dependency, meson will present an error that looks like this:

```
meson.build:84:0: ERROR:  Native dependency 'hogweed' not found
```

In RPM-based distributions, you can install the missing dependencies
automatically. For example, in Fedora:

```
$ sudo dnf install 'pkgconfig(hogweed)'
```

In deb-based distributions:

```
$ sudo apt install $(apt-file search --package-only hogweed)
```

In other distributions, you must research each dependency to determine which
package provides the required pkg-config file.

### Pinned Meson and native build caches

The native `./build.sh` launcher always invokes the recorded Meson fork via
`python3 third-party/Meson/meson.py` (Python 3.10+). It initializes a missing
checkout, verifies the recorded gitlink and rejects staged pin changes or a
dirty/mismatched checkout. No installed Meson is required. Manual Meson
commands elsewhere in this document remain supported.

The launcher resolves Homebrew once per invocation and fingerprints the native
tool and dependency environment, including Homebrew opt targets and pkg-config
metadata. Meson build directories include the Meson commit and environment key;
WebKit build/install directories include its commit and environment key.
Changed inputs use fresh caches instead of reusing stale compiler or library
paths. Existing build directories and global Homebrew caches are not deleted.
When a new cache is selected, specify any non-default Meson options again
(or use saved menuconfig settings). Explicit caller environment paths retain
precedence.

### Flag-sensitive incremental builds

The environment fingerprint includes compiler and linker selections,
language-specific flags, relevant SDK/search paths, native file contents
and the selected CMake toolchain file when readable. GNOME Web has a
separate configuration fingerprint that includes the complete ordered
Meson option list (including saved menuconfig settings). Changing or
removing options such as `-Dobjcpp_args=...`, `-Dobjc-arc=enabled`,
`-Dobjcpp-arc=disabled` or `-Db_lto=true` selects a different build
directory; omitted options no longer inherit an unrelated previous
configuration. Identical inputs reuse the same incremental build.
Application-only options do not invalidate the WebKit environment
cache. Old build directories are retained.

### Build environment variable precedence

The pinned Meson uses modern linker variable names (for example
`OBJCXX_LD`) before deprecated aliases such as `OBJCPP_LD`.
A native file's explicitly configured binary still takes precedence.

For the optional WebKit CMake configuration, the launcher prepends
`CPPFLAGS` to each C-family language's own environment flags only
in that subprocess. Meson continues to consume `CPPFLAGS` separately,
without duplicating the shared flags in the parent environment.
The cache fingerprint queries the configured `PKG_CONFIG` command,
including wrapper arguments, rather than always querying system pkg-config.

### Native C compiler seed

The launcher uses `build-aux/cc.sh` before Meson configuration. The seed
honors an explicitly supplied `CC` (including compiler wrappers), or tries
`cc`, the active Darwin toolchain's clang, then Clang/GCC candidates.
A compiler must compile and link a small native C program with the supplied
CFLAGS/CPPFLAGS/LDFLAGS; the output is never executed. No compiler is
installed or downloaded. The selected compiler is exported to both Meson
and the optional WebKit CMake build, and is included in the cache key.
An explicit `--native-file=...` defers compiler selection to Meson.

Run the seed independently with
`sh build-aux/homebrew-env.sh sh build-aux/cc.sh`. Its stdout is the
selected compiler command; diagnostics go to stderr.

### Clang compiler-family seed

`build-aux/clang.sh` discovers a working Clang C frontend independently
of generic `cc.sh` selection. It checks the compiler-defined
`__clang__` and `__clang_major__` macros in a native compile/link probe,
rather than trusting the executable name or a version banner. Both
Apple Clang and upstream LLVM Clang are supported. Discovery considers
PATH, the active Darwin toolchain, Homebrew LLVM and numerically sorted
versioned Clang executables. The output is never executed.

Run `sh build-aux/homebrew-env.sh sh build-aux/clang.sh` to discover Clang,
or set `CLANG=clang-24 ./build.sh` to require a particular Clang command
when CC is unset. An explicit CC or Meson native file still takes
precedence. The chosen driver is exported as CC and fingerprinted by
the existing build cache. C++, Objective-C and Objective-C++ retain
their independent seeds; ARC is still checked by Meson.

### Native C++ compiler seed

`build-aux/cxx.sh` shares the C seed's discovery and compile/link logic.
It honors `CXX` and `CXXFLAGS`, prefers the matching C++ driver for a
directly selected `CC`, and validates C++ standard-library linkage.
The forked WebKit build requires a successful C++ seed; Darwin system
builds try it without making C++ mandatory unless CXX is explicit.

Run the seed independently with
`sh build-aux/homebrew-env.sh sh build-aux/cxx.sh`.

### Native Objective-C compiler seed

On Darwin, `build-aux/objc.sh` independently validates a real .m source
against Foundation using `OBJC`, `CPPFLAGS`, `OBJCFLAGS` and `LDFLAGS`.
It honors explicit OBJC commands, including wrappers, without silently
substituting another compiler on failure. Otherwise the selected CC is
tried as a candidate before native driver discovery. C++ and
Objective-C++ flags are not used. The native Darwin desktop backend
requires a working Objective-C compiler even with ARC disabled.
The launcher exports OBJC before calculating the existing cache key;
explicit Meson native files retain compiler selection.

Run the seed independently with
`sh build-aux/homebrew-env.sh sh build-aux/objc.sh`.
The probe never executes the compiled program. Meson checks ARC separately.

### Native Objective-C++ compiler seed

On Darwin, `build-aux/objcxx.sh` independently probes a real .mm source
using Foundation and the C++ standard library, with `OBJCXXFLAGS`.
It honors explicit OBJCXX (including wrappers); a failed explicit choice
stops the build instead of silently selecting another compiler. Otherwise
the selected CXX is a candidate, not proof of Objective-C++ support.
A successful probe is exported as OBJCXX; if automatic discovery fails,
Meson retains responsibility for optional Objective-C++ detection.
Meson still independently checks ARC support, and native files retain
control over compiler selection.

Run the seed independently with
`sh build-aux/homebrew-env.sh sh build-aux/objcxx.sh`.
The older `cxx.sh --objcxx` invocation remains a compatibility alias.
CXX and OBJCXX are independently included in the existing build cache key.

### Objective-C and Objective-C++ ARC

On Darwin, the `objc-arc` (.m) and `objcpp-arc` (.mm) Meson feature
options independently default to `auto`. Each compiler is probed using
its own frontend and the target Apple frameworks. Use `enabled` to
require working ARC support or `disabled` to opt out. For example:

```sh
./build.sh -- -Dobjc-arc=enabled -Dobjcpp-arc=enabled
```

The Objective-C++ compiler is optional in automatic mode. The settings
are also available in menuconfig. An ARC-only Objective-C++ regression
target checks the actual .mm compiler flags when unit tests are enabled.
These flags affect GNOME Web sources only, not the separate WebKit CMake
build; WebKit retains its own ARC and non-ARC source configuration.

### Homebrew discovery on macOS

For a native macOS build, an optional environment helper makes existing Homebrew
libraries and build tools visible to Meson, including selected unlinked
(keg-only) formulae. From the source directory, run:

```sh
sh build-aux/homebrew-env.sh meson setup build
sh build-aux/homebrew-env.sh meson compile -C build
sh build-aux/homebrew-env.sh meson test -C build
```

For an existing build directory, use `meson setup --reconfigure build` through
the helper. Use the same helper for build commands that may reconfigure the
project. The helper checks `brew` on `PATH`, then the standard Homebrew location
for the running architecture. Use a Homebrew installation matching your target
architecture. Existing `PATH` and `PKG_CONFIG_PATH` entries retain priority;
additional paths apply only to the invoked command. No packages are installed or
updated. Additional formulae can be exposed through those environment variables.
Use explicit Meson machine files instead for cross builds.

Native macOS builds use AppKit and Foundation rather than libportal-gtk4.
Opening URLs and revealing files use NSWorkspace. Native web app installation,
launcher metadata, removal and background permission requests are not yet
implemented on macOS. They are disabled rather than reported as successful.
The Linux XDG portal backend is unchanged.
On macOS, generated website passwords use Security.framework's secure random
number generator instead of libpwquality. Other platforms retain libpwquality.
The memory diagnostics page uses Mach task information on macOS and reports
only the browser process; Linux retains its /proc/smaps breakdown. The
freedesktop default-browser prompt is disabled on macOS until native app
bundle registration and default-browser integration are implemented.

This is dependency discovery support, not a complete macOS port. A compatible
WebKitGTK build and all other required libraries and tools must still be
available, and the normal Meson version checks remain in effect.

### Native build helper

From the GNOME Web source root, run:

```sh
./build.sh
./build.sh --webkit-fork --test
./build.sh --update --webkit-fork
./build.sh --no-update
./build.sh --jobs 4 -- -Ddeveloper_mode=true
```

The default uses installed WebKitGTK. The explicit fork mode initializes
the pinned submodule if necessary (which may require network access),
builds it using CMake and Ninja, installs it into a private prefix under
`_build/webkit/<commit>/<environment-key>/install`, and configures GNOME Web against that prefix.
The helper refuses to build a dirty WebKit checkout or a checkout that
does not match the recorded pin. It also refuses staged pin changes.
For development with uncommitted WebKit changes, use the manual
instructions below.

Before configuration, the launcher checks for Git updates by default
(`WHP_SOURCE_UPDATE=auto`). A clean, attached GNOME Web checkout with a
configured upstream is pulled using fast-forward-only integration, without
recursive pulls or rebasing. The launcher then synchronizes and checks out
the recorded WebKit pin if fork mode is selected or WebKit is already
initialized. System-only builds do not download an unused WebKit checkout.
If the parent commit changes, the refreshed launcher is run once with the
same build options, without pulling again.

Use `--update` or `WHP_SOURCE_UPDATE=1` to require a successful refresh;
use `--no-update` or `WHP_SOURCE_UPDATE=0` to skip it. Automatic mode warns
and continues on an unchanged, clean checkout after a failed pull, or
skips updates when local changes, detached HEAD or a missing upstream
prevent safe updates. Attached Meson and WebKit development branches are preserved.
A failed submodule synchronization stops the build; review the checkout
and reconcile it to the recorded pin before retrying. Disabling updates
does not prohibit initializing missing pinned Meson or optional WebKit checkouts, so it
is not a general offline switch. The launcher never follows a submodule's
remote branch tip or automatically stages a new gitlink.

Both modes use the existing Homebrew discovery helper on macOS and reuse
their respective build directories under `_build`. Fork builds are separated
by the full WebKit commit ID. The default is two parallel build jobs to limit
memory pressure; use `--jobs N` to override it. Tests are opt-in with
`--test`. Additional Meson options go after `--` in `-Dname=value` or
`--option=value` form. Use manual configuration for cross builds.
The script never installs system packages or GNOME Web, deletes build
directories, independently advances dependency pins, or disables WebKit security features.

### Interactive build configuration

Run `./build.sh menuconfig` (or `./build.sh --menuconfig`) in a terminal.
The full-screen menu uses Python 3 and its standard-library curses module.
Use Up/Down to select an option, Left/Right to change a choice, or Enter to
edit a text or numeric field. In text fields, Left/Right and Home/End move the
cursor, Backspace/Delete remove characters, Ctrl-U clears the field, Enter
applies the edit and Esc cancels it. Home/End and Page Up/Down also navigate
the options list. Press s to save and exit, or q/Esc to discard changes.
Terminals without curses fall back to the numbered menu (with readline
editing when available). No third-party Python modules are required. Opening it does not pull Git
updates, initialize WebKit, configure Meson or compile anything.

Choose a numbered setting, enter a value, and press `s` to save and exit
or `q` to discard changes. Settings are stored as local JSON in
`_build/menuconfig.json` (not committed). Subsequent builds load them
automatically. Explicit launcher arguments and Meson options override
saved settings; `--system-webkit` and `--no-test` override saved fork
and test selections. An explicitly set `WHP_SOURCE_UPDATE` also takes
precedence over saved update preferences.

The menu covers WebKitGTK provider, jobs, Git updates, post-build tests,
developer mode, branding, application profile, unit tests, Granite,
manual pages, Ruffle, PHP diagnostics, libcurl and libgit2. Meson
`inherit` omits the option from the configuration fingerprint; it does
not reset an existing build directory. Empty profile and Ruffle asset
path entries also inherit; use explicit Meson options to clear these.
The GNOME Web installation prefix is configurable using an absolute path,
for example `/opt/vinroot`. It is passed to Meson as `-Dprefix=PATH`.
An empty value uses the configuration's default setting (normally `/usr/local`
for a fresh native build). Explicit `--prefix=PATH` or `-Dprefix=PATH`
arguments after the launcher's `--` override the saved value.
Changing the prefix configures installation paths; it does not install
GNOME Web automatically. The separate WebKit dependency installation
prefix is controlled by the launcher, not the menu.
The usual build step still performs dependency and API checks.

### Building with the pinned WebKit fork

The optional Git submodule at `third-party/WebKit` tracks an exact commit of
the project's WebKit fork. A normal Meson build does not initialize or build
this large dependency; installed WebKitGTK remains supported.

To opt in, run from the GNOME Web source root:

```sh
git submodule update --init -- third-party/WebKit
webkit_prefix="$HOME/.local/opt/gnome-web-webkit"
webkit_build="$HOME/.cache/gnome-web-webkit/build"
cmake -S third-party/WebKit -B "$webkit_build" -G Ninja \
  -DPORT=GTK -DUSE_GTK4=ON -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_INSTALL_PREFIX="$webkit_prefix" -DCMAKE_INSTALL_LIBDIR=lib
cmake --build "$webkit_build"
cmake --install "$webkit_build"

(
  export PKG_CONFIG_PATH="$webkit_prefix/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
  meson setup _build/webkit-fork -Dwebkit-fork-prefix="$webkit_prefix"
  meson compile -C _build/webkit-fork
  meson test -C _build/webkit-fork
)
```

Install the WebKitGTK build prerequisites for the target platform first.
On native macOS, use `sh build-aux/homebrew-env.sh` before the CMake and
Meson commands where needed to expose existing Homebrew dependencies.
For native macOS GTK builds, the pinned WebKit fork resolves the macOS SDK
before CMake's project() call. An explicit CMAKE_OSX_SYSROOT takes precedence
over SDKROOT; otherwise the public macosx SDK is selected through xcrun.
Check `xcrun --sdk macosx --show-sdk-path` if SDK discovery fails. The GTK
port rejects iOS-family SDKs and Mac Catalyst variants.

The GTK port defaults to disabled Gamepad API support on macOS, avoiding the
Linux-oriented libmanette dependency. Other GTK platforms retain their
previous default. WebXR is also disabled when gamepad support is off by the
existing WebKit feature dependency. An explicitly enabled gamepad build
still requires compatible libmanette >= 0.2.4. If reusing a manually
configured CMake cache with gamepads enabled, pass -DENABLE_GAMEPAD=OFF.
The native GameController backend for GTK is not yet implemented.

Native macOS GTK builds also default to USE_LIBDRM=OFF and USE_GBM=OFF.
WebKit's existing dependencies disable its separate GPU process when GBM
is off; this is not a blanket disable of WebGL or hardware acceleration.
Other platforms retain their existing defaults. Explicitly enabling DRM
or GBM still requires compatible libraries and device interfaces. For an
older manually configured CMake cache, pass -DUSE_LIBDRM=OFF -DUSE_GBM=OFF.
A native macOS graphics transport/backend replacement is not yet implemented.

The macOS GTK baseline also defaults to USE_LIBHYPHEN=OFF,
ENABLE_JOURNALD_LOG=OFF, USE_SYSPROF_CAPTURE=OFF and
USE_SYSTEM_SYSPROF_CAPTURE=OFF. This removes optional automatic dictionary
hyphenation and journald/Sysprof diagnostics dependencies, not ordinary
text layout or all logging and tracing. Libhyphen itself is portable, but
the GTK dictionary backend assumes Unix dictionary installation paths.
Other GTK platforms retain their previous defaults. Explicit CMake values
remain supported; system Sysprof requires USE_SYSPROF_CAPTURE=ON as before.
A native hyphenation replacement is not yet implemented. These defaults
apply to fresh CMake configurations; manually reused caches retain their
explicit settings.

The GTK port also defaults to USE_LIBBACKTRACE=OFF on macOS. Darwin's
existing backtrace(), backtrace_symbols() and dladdr() paths remain
available without the optional libbacktrace symbolizer. Linux defaults
are unchanged. An explicitly enabled libbacktrace build still requires
the external library; use -DUSE_LIBBACKTRACE=OFF for an older cache.

This still requires a working GTK/Quartz port of WebKit; Apple's system
WebKit framework is not a substitute for WebKitGTK. Platform-specific
dependency or build failures must be resolved in the WebKit fork rather
than bypassed by disabling security features.

The prefix option checks the two WebKitGTK pkg-config interfaces for a
consistent version and installation prefix. It does not prove binary
provenance, runtime library resolution or sandbox availability. Use a
dedicated prefix containing only the intended WebKit build, a fresh
Meson build directory when changing providers, and inspect the installed
browser's linked libraries and WebKit subprocess paths before runtime
testing. Update the submodule pin explicitly after validating a new
WebKit commit. Flatpak manifests retain their existing dependency sources.

### Legacy stylesheet compatibility

The pinned WebKit fork adds the historical Mozilla property `-moz-opacity`
as an alias of standard CSS `opacity`. It uses modern, non-inherited opacity
semantics, not pre-Gecko-1.7 inheritance behavior. Normal CSS parsing,
cascade and CSSOM handling apply; no page rewriting or script injection
is involved. This is a fork-specific compatibility extension, not an
additional CSS standard. Installed system WebKitGTK may not recognize it.

The engine regression test is
`LayoutTests/fast/css/legacy-moz-opacity.html` in WebKit. The change also
affects CSS feature detection for this spelling. Use the pinned fork mode
to test the implementation.

### Rebuilding Dependencies

Newcomers should try to avoid bugs that require making changes in WebKit or
other dependencies of Epiphany. Once you've contributed a few easier patches to
Epiphany and are ready to start making code changes in WebKit or other
dependencies, then your development setup becomes a bit more complicated. You
are welcome to use whatever method you prefer for development, but the
recommended method is to use either [Toolbox](https://containertoolbx.org/) or
[JHBuild](https://gnome.pages.gitlab.gnome.org/jhbuild/index.html). Here is an
example of how to build your own WebKit using JHBuild, assuming your JHBuild
installation prefix is `$HOME/jhbuild install/`:

```
$ git clone https://github.com/WebKit/WebKit.git WebKit
$ mkdir -p WebKit/WebKitBuild/GNOME
$ cd WebKit/WebKitBuild/GNOME
$ jhbuild run cmake -DCMAKE_BUILD_TYPE=RelWithDebInfo -DPORT=GTK -DDEVELOPER_MODE=ON -DCMAKE_INSTALL_PREFIX=$HOME/jhbuild/install/ -DCMAKE_INSTALL_LIBDIR=lib -GNinja ../..
$ jhbuild run ninja
$ jhbuild run cmake -P cmake_install.cmake
```

## Manifesto

A web browser is more than an application: it is a way of thinking, a way of
seeing the world. Epiphany's principles are simplicity, standards compliance,
and software freedom.

### Simplicity

Feature bloat and user interface clutter is evil.

Epiphany aims to present the simplest interface possible for a browser. Simple
does not necessarily mean less-powerful. The commonly-used browsers of today are
too big, buggy, and bloated. Epiphany is a small browser designed for the web:
not for mail, newsgroups, file management, instant messaging, or coffeemaking.
The UNIX philosophy is to design small tools that do one thing and do it well.

### Standards Compliance

The introduction of nonstandard features in browsers could make it difficult
or impossible to use alternative products like Epiphany if developers embrace
them. Alternative standards-complying browsers might not be able to fully access
websites making use of these features. The success of nonstandard features can
ultimately lead one browser to dominate the market.

Standards compliance ensures the freedom of choice. Epiphany aims to achieve
this.

### Software Freedom

Epiphany is not just free of cost; more importantly, the source code is made
available to you under a license that [respects your freedom](https://www.gnu.org/philosophy/philosophy.html).

Just as GNOME exists to oppose proprietary desktop software, Epiphany opposes
the dominance of the web by proprietary software web browsers. Today's chief
offender is Google Chrome, a browser that purports to be open source, yet
actually includes several proprietary components. In contrast, Epiphany is fully
free software.

## Human Interface

Epiphany follows the [GNOME Human Interface Guidelines](https://developer.gnome.org/hig).
Unless there are serious reasons to make an exception, not following the
guidelines will be considered a bug.

### GNOME Integration

Epiphany's main goal is to be integrated with GNOME, as well as similar
desktops (notably elementary OS). We don't aim to make Epiphany usable outside
these environments.

### Preferences

We are cautious about adding new preferences. Preferences can be added when they
make sense, but they should always be carefully-considered.
[Preferences come with a cost](https://ometer.com/preferences.html).

### Target Audience

We target nontechnical users by design. This happens to be 90% of the user
population. Technical details should not be exposed in the interface.

We target web users, not web developers. A few geek-oriented features, like the
web inspector, are welcome so long as they are non-obtrusive.

## Privacy Policy

The GNOME Web developers are grateful that Mozilla allows third-party use of its
Firefox Sync service. The following privacy policy statement is required to be
displayed on this website in order to comply with the terms of service for
Firefox Sync:

### Firefox Sync

By default, GNOME Web collects personal data, such as your bookmarks and web
browsing history. This data is stored locally on your computer for your own
personal use. It is never transmitted to the GNOME Web developers. It is never
transmitted to any third party unless you choose to enable optional Sync
integration. If Sync integration is enabled, your data is encrypted and
transmitted to Mozilla's Firefox Sync server, where it is stored in encrypted
form. Although GNOME Web uses the Firefox Sync service, GNOME Web is not
Firefox and is not produced or endorsed by Mozilla.

### Tracking Prevention

GNOME Web enables Intelligent Tracking Prevention by default. It includes many
other tracking prevention measures. [Refer to WebKit's tracking prevention
documentation for full details.](https://webkit.org/tracking-prevention/)

### Adblock

GNOME Web regularly downloads updated adblock filter lists from the
ublock-webkit-filters GitHub project. Users who are concerned about GNOME Web
automatically connecting to GitHub may disable this feature in Preferences.

## Contact Us

The recommended way to contact us is via the
[Epiphany discussion forum](https://discourse.gnome.org/tag/epiphany).
