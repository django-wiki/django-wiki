from django.apps import apps
from django.conf import settings as django_settings
from django.core.checks import Error
from django.core.checks import Warning
from django.template import Engine

INSTALLATION_DOCS_HINT = (
    "See https://django-wiki.readthedocs.io/en/latest/installation.html"
)


class Tags:
    required_installed_apps = "required_installed_apps"
    obsolete_installed_apps = "obsolete_installed_apps"
    context_processors = "context_processors"
    fields_in_custom_user_model = "fields_in_custom_user_model"
    compressor_settings = "compressor_settings"


REQUIRED_INSTALLED_APPS = (
    # module name, package name, error code, hint
    ("mptt", "django-mptt", "E001", None),
    ("sekizai", "django-sekizai", "E002", None),
    ("django.contrib.humanize", "django.contrib.humanize", "E003", None),
    (
        "django.contrib.contenttypes",
        "django.contrib.contenttypes",
        "E004",
        None,
    ),
    ("django.contrib.sites", "django.contrib.sites", "E005", None),
    # base_site.html loads the compress tag library
    ("compressor", "django-compressor", "E012", INSTALLATION_DOCS_HINT),
    # compressor only finds wiki.scss through the staticfiles finders
    (
        "django.contrib.staticfiles",
        "django.contrib.staticfiles",
        "E013",
        INSTALLATION_DOCS_HINT,
    ),
)

OBSOLETE_INSTALLED_APPS = (
    # obsolete module name, new module name, error code
    ("django_notify", "django_nyt", "E006"),
)

REQUIRED_CONTEXT_PROCESSORS = (
    # context processor name, error code
    ("django.contrib.auth.context_processors.auth", "E007"),
    ("django.template.context_processors.request", "E008"),
    ("sekizai.context_processors.sekizai", "E009"),
)

FIELDS_IN_CUSTOM_USER_MODEL = (
    # check function, field fetcher, required field type, error code
    ("check_user_field", "USERNAME_FIELD", "CharField", "E010"),
    ("check_email_field", "get_email_field_name()", "EmailField", "E011"),
)


def check_for_required_installed_apps(app_configs, **kwargs):
    errors = []
    for app in REQUIRED_INSTALLED_APPS:
        if not apps.is_installed(app[0]):
            errors.append(
                Error(
                    "needs %s in INSTALLED_APPS" % app[1],
                    hint=app[3],
                    id="wiki.%s" % app[2],
                )
            )
    return errors


def check_for_obsolete_installed_apps(app_configs, **kwargs):
    errors = []
    for app in OBSOLETE_INSTALLED_APPS:
        if apps.is_installed(app[0]):
            errors.append(
                Error(
                    "You need to change from %s to %s in INSTALLED_APPS and your urlconfig."
                    % (app[0], app[1]),
                    id="wiki.%s" % app[2],
                )
            )
    return errors


def check_for_context_processors(app_configs, **kwargs):
    errors = []
    # Pattern from django.contrib.admin.checks
    try:
        default_template_engine = Engine.get_default()
    except Exception:
        # Skip this non-critical check:
        # 1. if the user has a non-trivial TEMPLATES setting and Django
        #    can't find a default template engine
        # 2. if anything goes wrong while loading template engines, in
        #    order to avoid raising an exception from a confusing location
        # Catching ImproperlyConfigured suffices for 1. but 2. requires
        # catching all exceptions.
        pass
    else:
        context_processors = default_template_engine.context_processors
        for context_processor in REQUIRED_CONTEXT_PROCESSORS:
            if context_processor[0] not in context_processors:
                errors.append(
                    Error(
                        "needs %s in TEMPLATES[*]['OPTIONS']['context_processors']"
                        % context_processor[0],
                        id="wiki.%s" % context_processor[1],
                    )
                )
    return errors


def check_for_fields_in_custom_user_model(app_configs, **kwargs):
    errors = []
    from wiki.conf import settings

    if not settings.ACCOUNT_HANDLING:
        return errors
    import wiki.forms_account_handling
    from django.contrib.auth import get_user_model

    User = get_user_model()
    for (
        check_function_name,
        field_fetcher,
        required_field_type,
        error_code,
    ) in FIELDS_IN_CUSTOM_USER_MODEL:
        function = getattr(wiki.forms_account_handling, check_function_name)
        if not function(User):
            errors.append(
                Error(
                    "%s.%s.%s refers to a field that is not of type %s"
                    % (
                        User.__module__,
                        User.__name__,
                        field_fetcher,
                        required_field_type,
                    ),
                    hint="If you have your own login/logout views, turn off settings.WIKI_ACCOUNT_HANDLING",
                    obj=User,
                    id="wiki.%s" % error_code,
                )
            )
    return errors


def check_for_compressor_settings(app_configs, **kwargs):
    """
    The wiki's stylesheet is SCSS compiled by django-compressor and
    django-libsass. Missing settings only show up as a 500 on every page, so
    report them here. compressor itself is not imported: these checks must
    also run when it is not installed yet (wiki.E012).
    """
    errors = []
    # With COMPRESS_OFFLINE, pages only read the manifest that
    # "manage.py compress" wrote, and that command fails loudly by itself
    # without a precompiler. The settings used to serve pages may then
    # legitimately leave it out, and an Error here would block migrate.
    offline = getattr(django_settings, "COMPRESS_OFFLINE", False)
    precompilers = (
        getattr(django_settings, "COMPRESS_PRECOMPILERS", None) or ()
    )
    has_scss = any(
        isinstance(entry, (list, tuple))
        and entry
        and entry[0] == "text/x-scss"
        for entry in precompilers
    )
    if not offline and not has_scss:
        errors.append(
            Error(
                "needs a 'text/x-scss' entry in COMPRESS_PRECOMPILERS",
                hint="Add ('text/x-scss', 'django_libsass.SassCompiler'). "
                + INSTALLATION_DOCS_HINT,
                id="wiki.E014",
            )
        )
    # compressor raises ImproperlyConfigured while Django loads its models
    # when neither is set, so this is only reached before compressor is in
    # INSTALLED_APPS. Reporting it then saves a second round trip.
    if not (
        getattr(django_settings, "COMPRESS_ROOT", None)
        or django_settings.STATIC_ROOT
    ):
        errors.append(
            Error(
                "needs STATIC_ROOT (or COMPRESS_ROOT) to be set",
                hint="django-compressor writes the compiled stylesheet there. "
                + INSTALLATION_DOCS_HINT,
                id="wiki.E015",
            )
        )
    # Compiled files are written to COMPRESS_ROOT, which runserver does not
    # serve. A production web server serving STATIC_ROOT does not need the
    # finder, hence only a warning, and only in DEBUG.
    if (
        django_settings.DEBUG
        and "compressor.finders.CompressorFinder"
        not in django_settings.STATICFILES_FINDERS
    ):
        errors.append(
            Warning(
                "compressor.finders.CompressorFinder is not in "
                "STATICFILES_FINDERS, so the compiled stylesheet will not be "
                "found by the development server",
                hint=INSTALLATION_DOCS_HINT,
                id="wiki.W016",
            )
        )
    return errors
