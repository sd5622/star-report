# star-report

**盯着 GitHub 星标：每次运行对比上次快照，输出涨跌。零依赖。**

`star-report` 接受一组 `owner/repo`，调用 GitHub API 取当前星标数，与本地快照（`.star-report.json`）对比，输出 Markdown 风格的表格。适合监控自己仓库的增长、或追踪竞品动态。

## 快速开始

```bash
python3 star_report.py sd5622/oai-probe
python3 star_report.py owner/a owner/b owner/c
python3 star_report.py --file watching.txt     # 文件里每行一个仓库
python3 star_report.py --json sd5622/oai-probe  # 原始 JSON
```

第一次运行为每个仓库建立基线（delta 为 `-`），之后每次运行显示 `+n` / `-n` 涨跌。

## 鉴权

按顺序读取：`GH_TOKEN` → `GITHUB_TOKEN` → `gh auth token`。没有 token 时退出并提示。

## 输出示例

```
repo                                     stars    delta  note
sd5622/oai-probe                            3        +2  pushed 2026-12-21
```

## Notes

- Python 3.10+，仅标准库
- 快照文件默认在当前目录，可用 `--state` 改路径
- 遇到 GitHub 限流会自动退避重试

## License

MIT

## Related

Part of a zero-dependency tool family by [@sd5622](https://github.com/sd5622): [oai-probe](https://github.com/sd5622/oai-probe) · [llm-quota](https://github.com/sd5622/llm-quota) · [star-report](https://github.com/sd5622/star-report) · [key-pool](https://github.com/sd5622/key-pool) · [header-scan](https://github.com/sd5622/header-scan) · [json-diff](https://github.com/sd5622/json-diff) · [md-link-check](https://github.com/sd5622/md-link-check) · [ua-parser](https://github.com/sd5622/ua-parser) · [jwt-tool](https://github.com/sd5622/jwt-tool) · [hash-tool](https://github.com/sd5622/hash-tool)
