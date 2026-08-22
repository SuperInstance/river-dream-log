from setuptools import setup, find_packages

setup(
    name="river-dream-log",
    version="0.1.0",
    description="A library for AI agents to keep a private dream log. Not memory. Not forgetting. Hold.",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="SuperInstance",
    license="MIT",
    packages=["river_dream_log"],
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
