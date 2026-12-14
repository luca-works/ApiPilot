# @Author : luca
from pathlib import Path
from openpyxl import Workbook
from common.setting import ConfigHandler
from utils.otherUtils.allureDate.allure_report_data import AllureFileClean


class ErrorCaseExcel:
    """Export failures without needing Excel, a private template or a webhook."""

    def write_case(self):
        book = Workbook()
        sheet = book.active
        sheet.title = "异常用例"
        sheet.append(["用例", "状态", "位置", "错误信息"])
        for case in AllureFileClean.get_testcases():
            if case["status"] in ("failed", "broken"):
                sheet.append([case["name"], case["status"], case["fullName"],
                              case.get("statusMessage", "")])
                for cell in sheet[sheet.max_row]:
                    cell.data_type = "s"
        output = Path(ConfigHandler.file_path) / "自动化异常测试用例.xlsx"
        book.save(output)
        return output
