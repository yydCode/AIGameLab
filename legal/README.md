# 商业发行人工审批

自动检查只能识别已知依赖、资源路径、许可证文本和来源记录，不能代替版权归属判断。

完成全部逐文件独立重写、第三方清单复核和权利人审查后，由有权批准发行的人创建 `legal/COMMERCIAL_REWRITE_APPROVAL.md`，并写入以下独立一行：

```text
COMMERCIAL_REWRITE_REVIEW=APPROVED
```

在此文件和审批语句存在前，`scripts/check_commercial_compliance.py --scope release` 必须保持阻塞。
