# 示例配置说明

独立设备与实验图可直接用 [包裹工位](inspection-station.json) 或 [落锤试样布置](drop-setup.json) 调用 `generate_diagrams.py`。图中只展示相对位置，实际操作应遵循实验室的设备使用规范。

先看[三页工程样张](https://2011185725jk-ctrl.github.io/write-competition-application/figures/)。[手持检测仪](illustrated-job.json)从正文生成四类图。[双杯保温](field-notes.md)、[取餐时间](queue-study.md)、[咖啡车](daily-cost.md)和[英文管壁试验](pipe-trial.md)直接读取文本。[套筒支座](section-bearing.json)示范自定义零件、剖切和观察方向。所有项目均为虚构教学示例。[运行与修改](../references/original-graphics.md)

`depth-demo.json` 提供可运行的立体分解图与对照表示例。数据为虚构教学素材。另有两种基础输入格式：

1. `sample-content-map.json` —— 配合 `scripts/fill_docx.py` 填充**官方 `.docx` 模板**。
2. `sample-build-spec.json` —— 配合 `scripts/build_docx.py` 在**无官方固定模板**时从零生成规范排版 `.docx`。

```bash
# 路径 A：填充官方模板
python ../scripts/fill_docx.py official-template.docx output.docx --mapping sample-content-map.json

# 路径 B：从零生成排版文档
python ../scripts/build_docx.py sample-build-spec.json output.docx
python ../scripts/build_docx.py depth-demo.json demo.docx
```
