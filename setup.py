# -*- coding: utf-8 -*-
import setuptools
import os

with open("README.rst", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name="QSExt",
    version="1.0.0",
    author="scorpi000",
    author_email="scorpi000@sina.cn",
    maintainer="scorpi000",
    maintainer_email="scorpi000@sina.cn",
    description="Quant Studio Extensions",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    url="https://github.com/Scorpi000/QuantStudio/",
    license="GPLv3",
    platforms=["Windows"],
    python_requires=">=3.12",
    scripts=[],
    packages=setuptools.find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Operating System :: OS Independent",
        'Topic :: Office/Business :: Financial :: Investment'
    ],
    install_requires=[
        "QuantStudio",
        "pydantic>=2.11,<3",
        "dateparser",
        "click"
    ],
    extras_require={
        "factor-client": ["httpx>=0.28,<1", "pyarrow>=18,<30"],
        "factor-server": ["httpx>=0.28,<1", "pyarrow>=18,<30", "fastapi>=0.115,<1", "uvicorn>=0.30,<1"],
        "factor-mcp": ["httpx>=0.28,<1", "pyarrow>=18,<30", "fastmcp>=3.2,<4"],
    },
    package_data={
        "QSExt": ["Resource/*"],
        "QSExt.ReportGenerator.scenarios.brinson": ["brinson_report.html"],
    },
)
