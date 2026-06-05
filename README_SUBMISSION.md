# 提交包说明

本压缩包包含“网易云音乐颜人中五首歌曲评论数据爬取与情感可视化分析”完整提交材料。

## 推荐查看顺序

1. 打开 `Homework2_Solution_Template_Completed.md` 查看作业报告。
2. 打开 `index.html` 查看最终交互式可视化网页。
3. 查看 `images/` 中的静态报告配图。
4. 查看 `code/` 中的完整 Python 项目源码、数据和模板。

## 文件说明

- `Homework2_Solution_Template_Completed.md`：已填写完成的 Markdown 作业报告，图片使用相对路径引用。
- `index.html`：最终交互式 HTML，可直接双击打开。
- `images/`：Markdown 报告中引用的静态可视化图片。
- `assets/js/`：HTML 所需的本地 Plotly/ECharts 前端脚本。
- `assets/images/`：HTML 页面使用的歌手与歌曲图片。
- `code/`：完整项目代码、配置、模板、原始数据、清洗数据和报告生成脚本。

## 运行代码

进入 `code/` 目录后执行：

```bash
pip install -r requirements.txt
python run_all.py --skip-crawl
```

如需重新联网爬取：

```bash
python run_all.py --mode full
```

## GitHub

GitHub 仓库地址：https://github.com/zhouxingguo916-rgb/netease-yanrenzhong-comments
