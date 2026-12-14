#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Time   : 2022/3/29 15:01
# @Author : luca

import subprocess
import sys
from pathlib import Path
import pytest
from utils.otherUtils.get_conf_data import project_name, get_excel_report_switch
from utils.logUtils.logControl import INFO
from utils.otherUtils.get_conf_data import get_notification_type
from utils.noticUtils.weChatSendControl import WeChatSend
from utils.noticUtils.dingtalkControl import DingTalkSendMsg
from utils.noticUtils.sendmailControl import SendEmail
from Enums.notificationType_enum import NotificationType
from utils.noticUtils.feishuControl import FeiShuTalkChatBot
from utils.readFilesUtils.caseAutomaticControl import TestCaseAutomaticGeneration


def run():
    root = Path(__file__).resolve().parent
    INFO.logger.info(f"开始执行{project_name}项目...")
    TestCaseAutomaticGeneration().get_case_automatic()
    results = root / "report/results"
    code = pytest.main([str(root / "test_case"), "-q", "--alluredir", str(results),
                        "--clean-alluredir", *sys.argv[1:]])
    if get_notification_type() or get_excel_report_switch():
        subprocess.run(["allure", "generate", str(results), "-o", str(root / "report/html"), "--clean"], check=True)
        if get_excel_report_switch():
            from utils.otherUtils.allureDate.error_case_excel import ErrorCaseExcel
            ErrorCaseExcel().write_case()
        if get_notification_type() == NotificationType.DEFAULT.value:
            pass
        elif get_notification_type() == NotificationType.DING_TALK.value:
            DingTalkSendMsg().send_ding_notification()
        elif get_notification_type() == NotificationType.WECHAT.value:
            WeChatSend().send_wechat_notification()
        elif get_notification_type() == NotificationType.EMAIL.value:
            SendEmail().send_main()
        elif get_notification_type() == NotificationType.FEI_SHU.value:
            FeiShuTalkChatBot().post()
        else:
            raise ValueError("通知类型配置错误，暂不支持该类型通知")
    return code


if __name__ == "__main__":
    raise SystemExit(run())
