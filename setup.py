from setuptools import setup
import sys


setup(
    
    name = "sphinx_aimms_theme",
    version = '1.1.2',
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
    install_requires=[
       'sphinx>=4.5',
       'sphinx_rtd_theme>=1.3',
       'sphinx-design>=0.5',
       'pagefind[extended]>=1.4',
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
