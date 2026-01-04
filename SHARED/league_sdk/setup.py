from setuptools import setup

setup(
    name="league_sdk",
    version="1.0.0",
    description="MCP-based league management SDK",
    packages=["league_sdk"],
    package_dir={"league_sdk": "."},
    install_requires=[
        "flask>=3.0.0",
        "requests>=2.31.0",
    ],
    python_requires=">=3.10",
)

