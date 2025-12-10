from setuptools import setup, find_packages
from pathlib import Path

this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="uk_fast_geotag",
    version="2.0.0",
    description="Швидка офлайн NER модель для розпізнавання українських топонімів",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/your-repo/uk_fast_geotag",
    license="MIT",
    packages=find_packages(where="scripts"),
    package_dir={"": "scripts"},
    python_requires=">=3.8",
    install_requires=[
        "spacy>=3.7.0,<4.0.0",
        "spacy-transformers>=1.3.0,<2.0.0",
        "pymorphy3>=1.0.0",
        "pymorphy3-dicts-uk>=2.4.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
        "api": [
            "fastapi>=0.100.0",
            "uvicorn>=0.23.0",
            "pydantic>=2.0.0",
        ],
        "geo": [
            "geopy>=2.3.0",
            "folium>=0.14.0",
        ]
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Text Processing :: Linguistic",
        "Natural Language :: Ukrainian",
    ],
    keywords=[
        "nlp",
        "ner",
        "named-entity-recognition",
        "ukrainian",
        "spacy",
        "geolocation",
        "geotagging",
    ],
    project_urls={
        "Bug Reports": "https://github.com/your-repo/uk_fast_geotag/issues",
        "Source": "https://github.com/your-repo/uk_fast_geotag",
        "Documentation": "https://github.com/your-repo/uk_fast_geotag/blob/main/README.md",
    },
    include_package_data=True,
    zip_safe=False,
)