#!/usr/bin/env python
"""
Host-level Ambari SCRIPT alert: detect uninitialized JournalNode by checking
whether dfs.journalnode.edits.dir is empty.

Configured via hdfs-site/dfs.journalnode.edits.dir (default often
/app/hadoop/hdfs/journal). An empty (or missing) edits directory means the
JournalNode journal has not been initialized, even if the process is running.
"""

import logging
import os

try:
  from urlparse import urlparse  # Python 2
except ImportError:
  from urllib.parse import urlparse  # Python 3

RESULT_STATE_OK = 'OK'
RESULT_STATE_CRITICAL = 'CRITICAL'
RESULT_STATE_UNKNOWN = 'UNKNOWN'

JN_EDITS_DIR_KEY = '{{hdfs-site/dfs.journalnode.edits.dir}}'

logger = logging.getLogger('ambari_alerts')


def get_tokens():
  """
  Tokens Ambari will resolve from cluster configs and pass into execute().
  """
  return (JN_EDITS_DIR_KEY,)


def _split_csv(value):
  if value is None:
    return []
  items = []
  for part in str(value).split(','):
    part = part.strip()
    if part:
      items.append(part)
  return items


def _normalize_dir(path_value):
  """
  Support plain paths and file:// URIs.
  """
  if path_value is None:
    return None
  path_value = str(path_value).strip()
  if not path_value:
    return None
  parsed = urlparse(path_value)
  if parsed.scheme in ('', 'file'):
    return parsed.path if parsed.path else path_value
  return path_value


def _is_dir_empty(path):
  """
  True if path does not exist, is not a directory, or has no entries.
  """
  if not os.path.isdir(path):
    return True
  try:
    return len(os.listdir(path)) == 0
  except OSError as ex:
    logger.warning('Unable to list JournalNode edits dir {0}: {1}'.format(path, str(ex)))
    return True


def execute(configurations={}, parameters={}, host_name=None):
  """
  Returns (result_code, [label_text]).
  """
  if configurations is None:
    return (RESULT_STATE_UNKNOWN, ['There were no configurations supplied to the script.'])

  if JN_EDITS_DIR_KEY not in configurations or not configurations.get(JN_EDITS_DIR_KEY):
    return (RESULT_STATE_UNKNOWN, [
      '{0} is required but missing.'.format(JN_EDITS_DIR_KEY)
    ])

  edits_dirs = []
  for raw_dir in _split_csv(configurations.get(JN_EDITS_DIR_KEY)):
    normalized = _normalize_dir(raw_dir)
    if normalized:
      edits_dirs.append(normalized)

  if not edits_dirs:
    return (RESULT_STATE_UNKNOWN, ['dfs.journalnode.edits.dir resolved to an empty path.'])

  empty_dirs = []
  ok_dirs = []

  for edits_dir in edits_dirs:
    if _is_dir_empty(edits_dir):
      empty_dirs.append(edits_dir)
    else:
      ok_dirs.append(edits_dir)

  host = host_name if host_name else 'this host'

  if empty_dirs:
    msg = (
      'JournalNode on {0} appears uninitialized: edits dir is empty or missing.\n'
      'Empty/missing path(s):\n{1}'
    ).format(host, '\n'.join(empty_dirs))
    logger.warning(msg)
    return (RESULT_STATE_CRITICAL, [msg])

  return (RESULT_STATE_OK, [
    'JournalNode edits dir is not empty (initialized).\nChecked:\n{0}'.format('\n'.join(ok_dirs))
  ])
