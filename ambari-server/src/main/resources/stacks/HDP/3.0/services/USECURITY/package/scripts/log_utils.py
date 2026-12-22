#!/usr/bin/env python
# -*- coding: utf-8 -*-
# logger_util.py
import os
import time


class Logger:

  def __init__(self, log_file=None, log_flag=None):

    self.install_log_file = log_file
    self.log_flag = log_flag
    # 如果已经初始化过日志，则不再重复初始化
    if hasattr(self, 'logger'):
      return

    """
    初始化日志文件
    """
    # 确保日志目录存在
    log_dir = os.path.dirname(self.install_log_file)
    if not os.path.exists(log_dir):
      try:
        os.makedirs(log_dir)
        # 设置目录权限，确保用户可以写入
        os.chmod(log_dir, 0o755)
      except OSError as e:
        print("Failed to create log directory %s: %s" % (log_dir, str(e)))
        # 如果无法创建日志目录，使用临时日志文件，但请确保用户有权限写入，这里必须使用存在的目录
        self.install_log_file = "/tmp/openldap-installer.log"

  def _log(self, message):
    """
    记录日志到文件并打印到控制台
    """
    # 获取当前时间戳并格式化日志消息
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S,") + str(int(time.time() * 1000))[-3:]
    log_message = "%s - [ %s ] - %s\n" % (timestamp, self.log_flag, message)

    # 将日志消息追加写入日志文件
    with open(self.install_log_file, 'a') as f:
      f.write(log_message)

    # 在控制台打印日志消息（去除换行符）
    print(log_message.strip())

  def log(self, message):

    self._log(message)


# 如果直接运行此文件，测试日志功能
if __name__ == "__main__":
  # 初始化日志工具类
  logger = Logger("/tmp/install.log", "LDAP Kerberos HA 。，。")
  # 记录日志
  logger.log("This is an log message")
