from setuptools import setup, find_packages

setup(
    name="my_python_package",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[],  # List your package dependencies here
    entry_points={
        "console_scripts": [
            "greet=my_package.module:greet",
        ],
    },
)