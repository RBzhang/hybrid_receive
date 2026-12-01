# Git 仓库与数据目录说明

本文说明分析成果的 Git 发布位置，以及它与接收机工程、原始数据目录的关系。核对日期：2026-12-01。

## 三者的关系

| 名称 | 用途 | Git 关系 |
|---|---|---|
| [`RBzhang/hybrid_receive`](https://github.com/RBzhang/hybrid_receive) | 分析代码、报告、统计表和图表的发布仓库 | 默认分支为 `main`；分析成果提交到这里 |
| 本机接收机工程 `wireless-cam` | GNU Radio 接收机及当前实验工作目录 | 有自己的 `.git` 和提交历史；其 `origin` 不是 `hybrid_receive` |
| 本机 `receivedImage/` | 原始图像、解码元数据及 FC32 IQ | 本次核对时没有独立的 `.git`；它属于上级接收机工程的工作目录 |

在 `receivedImage/` 内执行 Git 命令，Git 会沿目录向上查找并使用接收机工程的 `.git`。因此，不能从该目录直接把分析成果推送到 `hybrid_receive`。相似名称的其他 GitHub 仓库也不能代替上述发布仓库；推送前应核对完整远端地址。

`hybrid_receive` 的 `.gitignore` 排除了 `receivedImage/`。公开仓库保存分析脚本和可复查的结果，原始接收数据保留在本机。数据配对与本次 200 kSPS 重采集批次见 [RECEIVED_DATA_GUIDE.md](RECEIVED_DATA_GUIDE.md)，重算顺序见 [analysis/README.md](analysis/README.md)。2026-12-01 的分析更新见提交 [`025724b`](https://github.com/RBzhang/hybrid_receive/commit/025724bcf99de9c43d5c322588469d427aa9b2c7)。

## 独立检出并更新分析

在自选位置单独检出分析仓库，不要在 `receivedImage/` 中运行 `git init`，也不要改写接收机工程的 `origin` 来混用两个仓库：

```bash
git clone git@github.com:RBzhang/hybrid_receive.git hybrid_receive
cd hybrid_receive
git switch main
git remote get-url origin
git rev-parse --show-toplevel
```

分析脚本从该检出目录中的相对路径 `receivedImage/` 读取数据。可让此路径指向已有的本机数据目录；若使用符号链接，请在本地 `.git/info/exclude` 中加入 `/receivedImage`，避免将链接本身误加入暂存区。`.git/info/exclude` 不会随提交发布。

开始修改前，先确认工作区状态并同步 `main`：

```bash
git status --short --branch
git pull --ff-only origin main
```

重算并审阅报告、代码、表格和图表后，只对需要发布的文件执行 `git add -- 文件路径`。检查暂存内容，再提交并推送：

```bash
git diff --cached --name-status
git diff --cached --check
git commit -m "Update analysis for new IQ captures"
git push origin main
```

推送前再次确认 `git remote get-url origin` 返回 `RBzhang/hybrid_receive.git`，且 `git branch --show-current` 返回 `main`。如果本地和远端都出现新提交，先检查分叉并同步；不要直接强制推送。原始 IQ、接收图像及临时输出不属于这次分析提交。

## 排查当前目录

不确定终端正位于哪个仓库时，执行：

```bash
git rev-parse --show-toplevel
git remote get-url origin
git branch --show-current
```

第一条给出实际 Git 工作区根目录，第二条给出推送目标，第三条给出当前分支。三项均核对无误后再提交或推送。
