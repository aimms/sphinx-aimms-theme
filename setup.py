from setuptools import setup
import sys


setup(
    
    name = "sphinx_aimms_theme",
    version = '1.5.4',
    license = "MIT",
    packages= ['sphinx_aimms_theme'],
    url = "https://github.com/aimms/sphinx-aimms-theme",
    description = 'AIMMS theme for Sphinx',
    long_description='Please refer to https://github.com/aimms/sphinx-aimms-theme#readme',
    author = "AIMMS User Support",
    author_email = "support@aimms.com",

    
    entry_points = {
        'sphinx.html_themes': [
            'sphinx_aimms_theme = sphinx_aimms_theme',
        ]        
    },
    # The one Sphinx stack of every aimms help site. The docs repos list only
    # sphinx-aimms-theme in pyproject.toml, so a theme release moves all of them together
    # and no site can drift to other versions (the lint fails on any other dependency).
    install_requires=[
       'sphinx==8.1.3',
       'sphinx-rtd-theme==3.0.2',
       'sphinx-design==0.6.1',
       'sphinxcontrib-bibtex==2.6.3',
       'sphinxcontrib-spelling==8.0.1',
       'sphinx-sitemap==2.6.0',
       'sphinx-last-updated-by-git==0.3.8',
       'aimms-pygments-style==2020.7.8',
       'pagefind[extended]==1.6.0',
    ],
    package_data={'sphinx_aimms_theme': [
        'theme.conf',
        '*.html',
        'static/aimms_css/*.*',
        'static/*.*',
        'static/icons/*.*',
        'icons/*.svg',
        'ai_guidelines/*.md',
        'ai_guidelines/*.txt',
        'ai_guidelines/sites/*.md',
    ]},
    include_package_data=True,

)
