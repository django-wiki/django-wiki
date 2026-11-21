Customization
=============

See :doc:`settings` for the settings that can be used to configure
django-wiki. Other ways to customize django-wiki for your use are listed below.

Templates
---------

django-wiki can be customized by providing your own templates.

All templates used by django-wiki inherit from ``wiki/base.html``, which in
turn simply inherits from ``wiki/base_site.html`` (adding
nothing). ``wiki/base_site.html`` provides a complete HTML page, but provides a
number of blocks that you might want to override. The most useful are:

* ``wiki_site_title``
* ``wiki_header_branding``
* ``wiki_header_navlinks``

These can be overridden to provide your own branding and links in the top bar of
the page, as well as in browser window title. The ``wiki/base_site.html``
template uses Bootstrap 5, so the following example shows how to use this in
practice, assuming you want a single link to your home page, and one to the
wiki. Add the following as ``wiki/base.html`` somewhere in your
``TEMPLATE_DIRS``:

.. code-block:: html+django

   {% extends "wiki/base_site.html" %}
   {% load static %}

   {% block wiki_site_title %} - Wiki{% endblock %}

   {% block wiki_header_branding %}
   <a href="{% url 'wiki:root' %}" class="d-flex align-items-center mb-2 mb-lg-0 link-body-emphasis text-decoration-none">
      <img height="40" class="me-2" src="{% static 'wiki/img/django-wiki-logo.svg' %}">
   </a>
   <a class="navbar-brand" href="/">Your brand</a>
   {% endblock %}

   {% block wiki_header_navlinks %}
     <li><a href="https://django-wiki.org" class="nav-link px-2 link-secondary">django-wiki</a></li>
   {% endblock %}

Styles and JavaScript
---------------------

django-wiki ships its styles as SCSS (Bootstrap 5 plus the wiki's own rules) and
compiles them with django-compressor and django-libsass, see :doc:`installation`.
The entry point is ``wiki/wiki-bootstrap/wiki.scss``.

To restyle the wiki, write your own SCSS file that sets Bootstrap or wiki
variables and then imports the wiki. django-libsass resolves imports through
the staticfiles finders, so the wiki is found by its static path. The wiki's
color variables are ``!default``, so the values you set first win:

.. code-block:: scss

   // yourapp/static/css/wiki.scss
   $primary: #c0392b;
   $font-family-sans-serif: "Inter", system-ui, sans-serif;

   @import "wiki/wiki-bootstrap/wiki";

   // your own rules, with every Bootstrap mixin and variable available
   .wiki-article blockquote { border-left: 4px solid $primary; }

Then point the ``wiki_stylesheets`` block at it in your ``wiki/base.html``.
This replaces the wiki's stylesheet rather than adding a second one, so there
is no need to include ``wiki.scss`` separately or to import compiled CSS:

.. code-block:: html+django

   {% extends "wiki/base_site.html" %}
   {% load static compress %}

   {% block wiki_stylesheets %}
   {% compress css %}
     <link type="text/x-scss" href="{% static 'css/wiki.scss' %}" rel="stylesheet" media="screen">
   {% endcompress %}
   {% endblock %}

The Font Awesome webfonts are located with django-libsass's ``static()`` SCSS
function, so their URLs follow ``STATIC_URL`` (a CDN included) no matter where
your SCSS file lives. If you set ``LIBSASS_CUSTOM_FUNCTIONS``, keep
``'static': django_libsass.static`` in it, otherwise the icons only load when
``wiki.scss`` itself is the compiled file. To serve the webfonts from somewhere
else, set ``$fa-font-path`` before the import:

.. code-block:: scss

   $fa-font-path: "https://fonts.example.com/font-awesome/webfonts";

   @import "wiki/wiki-bootstrap/wiki";

Code blocks are highlighted with Pygments classes under ``.codehilite``, and
follow the light and dark color modes. Their background and text color come
from the ``--wiki-code-bg`` and ``--wiki-code-fg`` custom properties, which can
be overridden in your SCSS.

Bootstrap's JavaScript is included by ``wiki/base_site.html`` from
``wiki/js/bootstrap.bundle.js`` (Bootstrap 5.3, Popper included). If your own
templates loaded ``wiki/bootstrap/js/bootstrap.bundle.min.js`` or
``wiki/bootstrap/js/bootstrap.min.js``, those files no longer exist; use the
new path, or skip it entirely on pages that extend ``wiki/base_site.html``.

Site
----

You can override default django-wiki ``wiki.sites.site`` urls/views site implementation
with your own: override by setting the :attr:`~.WikiConfig.default_site` attribute
of a custom ``AppConfig`` to the dotted import path of either a ``WikiSite`` subclass
or a callable that returns a site instance.

.. code-block:: python

    # myproject/sites.py

    from wiki.sites import WikiSite

    class MyWikiSite(admin.WikiSite):
        ...

.. code-block:: python

    # myproject/apps.py

    from wiki.apps import WikiConfig

    class MyWikiConfig(WikiConfig):
        default_site = 'myproject.sites.MyWikiSite'

.. code-block:: python

    # myproject/settings.py

    INSTALLED_APPS = [
        ...
        'myproject.apps.MyWikiConfig',  # replaces 'wiki.apps.WikiConfig'
        ...
    ]
