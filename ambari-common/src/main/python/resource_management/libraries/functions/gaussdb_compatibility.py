#!/usr/bin/env python
"""
GaussDB PG vs A/O (ORA) compatibility helpers.

JDBC identity (com.huawei.gaussdb.jdbc.Driver / jdbc:gaussdb://) is the same
for all modes. Dialect is chosen from DBCOMPATIBILITY:

  PG              -> PostgreSQL SQL
  A / O / ORA     -> Oracle-compat SQL (Ambari meta-DB only)

Hive schematool and Ranger/KMS EclipseLink always use the PostgreSQL path on
GaussDB: real Oracle SQL / OraclePlatform fail on GaussDB A/O.
"""
import re

from resource_management.core.logger import Logger

ORACLE_PLATFORM = "org.eclipse.persistence.platform.database.OraclePlatform"
POSTGRES_PLATFORM = "org.eclipse.persistence.platform.database.PostgreSQLPlatform"
COMPAT_MARKER = "QUERY_RESULT="
SHOW_SQL_COMPATIBILITY = "SHOW sql_compatibility"


def normalize_gaussdb_compatibility(value):
  """Return 'PG', 'A' (covers A/O/ORA), or None (AUTO / unknown)."""
  if value is None:
    return None
  raw = str(value).strip()
  if not raw:
    return None
  if "|" in raw:
    raw = raw.split("|")[-1].strip()
  upper = raw.upper()
  if upper in ("AUTO", ""):
    return None
  if upper in ("PG", "POSTGRES", "POSTGRESQL"):
    return "PG"
  if upper in ("A", "O", "ORA", "ORACLE"):
    return "A"
  return None


def is_gaussdb_oracle_compat(value):
  return normalize_gaussdb_compatibility(value) == "A"


def hive_db_type_for_gaussdb(compatibility, fallback="postgres"):
  """Always postgres schematool for GaussDB JDBC (A/O and PG)."""
  return "postgres"


def jdbc_dialect_for_gaussdb(compatibility, fallback_oracle=True):
  """Always PostgreSQLPlatform for GaussDB JDBC (A/O and PG). Ranger OraclePlatform fails on GaussDB."""
  return POSTGRES_PLATFORM


def _parse_query_result(output):
  if not output:
    return None
  for line in str(output).splitlines():
    line = line.strip()
    if line.startswith(COMPAT_MARKER):
      return normalize_gaussdb_compatibility(line[len(COMPAT_MARKER):])
  match = re.search(r"sql_compatibility\s*[|=]\s*([A-Za-z]+)", str(output), re.I)
  if match:
    return normalize_gaussdb_compatibility(match.group(1))
  return None


def detect_gaussdb_compatibility_via_jdbc(java_exec, classpath, jdbc_url, user, password, driver,
                                          extra_sql=SHOW_SQL_COMPATIBILITY):
  """
  Run DBConnectionVerification with an extra SQL argument and parse QUERY_RESULT.
  Returns 'PG', 'A', or None.
  """
  if not java_exec or not classpath or not jdbc_url or not driver:
    return None
  try:
    from resource_management.core import shell
    from resource_management.core.utils import PasswordString
    cmd = (java_exec, "-cp", classpath, "org.apache.ambari.server.DBConnectionVerification",
           jdbc_url, user or "", PasswordString(password or ""), driver, extra_sql)
    code, out = shell.call(cmd, shell=False, quiet=True)
    detected = _parse_query_result(out)
    if detected:
      Logger.info("Detected GaussDB compatibility={0} from {1}".format(detected, extra_sql))
      return detected
    Logger.warning("GaussDB compatibility detect returned no result (exit={0}): {1}".format(code, out))
  except Exception as ex:
    Logger.warning("Failed to detect GaussDB compatibility via JDBC: {0}".format(str(ex)))
  return None


def resolve_gaussdb_compatibility(configured, java_exec=None, classpath=None, jdbc_url=None,
                                  user=None, password=None, driver=None, fallback="A"):
  """
  Prefer explicit PG/A/O. If AUTO, detect from the target database. Last resort: fallback.
  """
  normalized = normalize_gaussdb_compatibility(configured)
  if normalized:
    Logger.info("Using configured GaussDB compatibility={0}".format(normalized))
    return normalized
  detected = detect_gaussdb_compatibility_via_jdbc(
      java_exec, classpath, jdbc_url, user, password, driver)
  if detected:
    return detected
  Logger.warning("GaussDB compatibility AUTO detect failed; using fallback={0}. "
                 "Set gaussdb_compatibility=PG or A (O/ORA) explicitly.".format(fallback))
  return fallback
