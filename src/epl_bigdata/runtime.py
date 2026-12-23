"""Bootstrapper otomatis runtime lokal Spark/Java/Hadoop untuk Windows, Linux, dan Colab."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pyspark.sql import SparkSession


def configure_local_runtime(project_root: Path) -> dict[str, str]:
    """Configure JAVA_HOME, HADOOP_HOME, PATH, and PYTHONPATH from bundled runtime/ if present.

    Falls back gracefully to system environment variables (e.g., Google Colab / Linux).
    """
    runtime_dir = project_root / "runtime"
    configured: dict[str, str] = {}

    # 1. Bundled Eclipse Temurin JDK 17
    jdk_candidates = sorted(runtime_dir.glob("jdk/**/bin/java.exe"))
    if not jdk_candidates:
        jdk_candidates = sorted(runtime_dir.glob("jdk/**/bin/java"))
    if jdk_candidates and not os.environ.get("JAVA_HOME"):
        java_home = jdk_candidates[0].parent.parent
        os.environ["JAVA_HOME"] = str(java_home)
        configured["JAVA_HOME"] = str(java_home)
    elif os.environ.get("JAVA_HOME"):
        configured["JAVA_HOME"] = os.environ["JAVA_HOME"]

    # 2. Bundled Hadoop winutils (Windows)
    hadoop_candidates = sorted(runtime_dir.glob("hadoop/**/bin/winutils.exe"))
    if hadoop_candidates and not os.environ.get("HADOOP_HOME"):
        hadoop_home = hadoop_candidates[0].parent.parent
        os.environ["HADOOP_HOME"] = str(hadoop_home)
        configured["HADOOP_HOME"] = str(hadoop_home)
    elif os.environ.get("HADOOP_HOME"):
        configured["HADOOP_HOME"] = os.environ["HADOOP_HOME"]

    # 3. Prepend bin directories to PATH
    path_entries = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    for env_key in ("JAVA_HOME", "HADOOP_HOME"):
        base = os.environ.get(env_key)
        if base:
            bin_dir = str(Path(base) / "bin")
            if bin_dir not in path_entries:
                path_entries.insert(0, bin_dir)
    os.environ["PATH"] = os.pathsep.join(path_entries)

    # 4. Add bundled pydeps if present and not yet on sys.path
    pydeps_dir = runtime_dir / "pydeps"
    if pydeps_dir.exists():
        pydeps_str = str(pydeps_dir)
        if pydeps_str not in sys.path:
            sys.path.insert(0, pydeps_str)
        existing_pypath = os.environ.get("PYTHONPATH", "")
        if pydeps_str not in existing_pypath.split(os.pathsep):
            os.environ["PYTHONPATH"] = (
                f"{pydeps_str}{os.pathsep}{existing_pypath}" if existing_pypath else pydeps_str
            )
        configured["PYTHONPATH"] = pydeps_str

    # 5. Bind Spark Python worker to the active interpreter
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    configured["PYTHON"] = sys.executable

    return configured


def create_spark_session(
    project_root: Path,
    app_name: str = "EPL-BigData-Deliverable",
    shuffle_partitions: int = 8,
) -> SparkSession:
    """Bootstrap local runtime and initialize a configured SparkSession."""
    configure_local_runtime(project_root)

    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.ansi.enabled", "false")
        .config("spark.sql.shuffle.partitions", str(shuffle_partitions))
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
