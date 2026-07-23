# 淘宝用户行为分析项目交接说明

这份文件用于把当前项目转移到另一台电脑后，让新的 Codex 或自己快速接上进度。

## 项目目标

做一个面向数据分析实习求职的作品集项目：基于淘宝公开用户行为数据，分析用户行为、转化漏斗、高意向未购买用户，并沉淀 SQL、Notebook、README 和中文学习笔记。

这个项目不是只展示图表，而是展示完整的数据分析能力：

- 理解业务问题
- 处理大体量 CSV
- 做数据质量检查
- 用 SQL / Python 计算指标
- 解释转化漏斗
- 做用户分群
- 写出可复盘的中文学习笔记

## 当前项目目录

项目根目录：

`C:\Users\100626\Documents\Codex\2026-07-20\new-chat-2\taobao-user-growth-analytics`

核心目录：

- `data/raw/`：原始数据，包含 3G 左右的 `UserBehavior.csv`
- `data/processed/`：分析生成的中间结果和练习样本
- `scripts/`：Python 分析脚本
- `sql/`：SQL 练习和分析逻辑
- `notebooks/`：Jupyter Notebook
- `docs/`：中文学习笔记和项目说明
- `reports/figures/`：图表输出

## 原始数据

原始数据文件：

`data/raw/UserBehavior.csv`

数据来自阿里/淘宝公开用户行为数据，原始文件没有表头，共 5 列：

1. `user_id`
2. `item_id`
3. `category_id`
4. `behavior_type`
5. `timestamp`

行为类型：

- `pv`：浏览
- `fav`：收藏
- `cart`：加购
- `buy`：购买

注意：这个 3G 原始文件太大，不适合上传 GitHub。

## 已完成内容

### 1. 项目结构

已经创建了完整的数据分析项目结构，包括：

- `README.md`
- `requirements.txt`
- `data/`
- `scripts/`
- `sql/`
- `notebooks/`
- `docs/`
- `reports/`

### 2. 数据质量检查

已完成大文件基础检查，核心结论：

- 原始可读取行数约 `100,150,489`
- 官方业务窗口内有效数据约 `100,095,231`
- 行为类型包括 `pv/fav/cart/buy`
- 官方时间窗口大致为北京时间 `2017-11-25` 到 `2017-12-03`

相关文件：

- `scripts/profile_raw_data_duckdb.py`
- `sql/01_data_quality.sql`
- `docs/lesson_01_data_quality.md`

### 3. 转化漏斗分析

已完成用户级转化漏斗。

核心口径：把行为明细聚合到用户粒度，判断用户是否浏览、收藏/加购、购买。

相关文件：

- `scripts/calculate_funnel_metrics.py`
- `sql/02_funnel_analysis.sql`
- `docs/lesson_02_funnel_analysis.md`

重要提醒：

事件占比中的购买占比不等于用户转化率。漏斗分析要先明确是“事件粒度”还是“用户粒度”。

### 4. 用户分群分析

已完成用户分群：

- `01_buyer`：已购买用户
- `02_high_intent_no_buy`：高意向未购买用户
- `03_hesitant_no_buy`：犹豫未购买用户
- `04_browse_only`：只浏览用户

相关文件：

- `scripts/analyze_user_segments.py`
- `sql/03_user_segmentation.sql`
- `docs/lesson_03_user_segmentation.md`
- `notebooks/03_user_segmentation.ipynb`
- `reports/figures/03_user_segment_distribution.png`

注意：分群只是业务诊断，不是因果结论。数据里没有价格、库存、优惠券、支付失败等信息，不能直接断言用户为什么没买。

### 5. MySQL 练习样本

已经从 3G 原始文件中抽取前 `100,000` 行，生成小样本用于练 MySQL。

样本文件：

`data/processed/user_behavior_sample_100k.csv`

用途：

- 练 MySQL 建表
- 练 CSV 导入
- 练行数检查
- 练 `pv/fav/cart/buy` 分布
- 练 Unix timestamp 转日期
- 练第一版转化漏斗 SQL

相关 SQL：

`sql/00_mysql_practice_with_sample.sql`

注意：这个 10 万行样本只用于学习 SQL，不用于最终项目结论。

## 当前最推荐下一步

如果继续做作品集项目，下一步建议做：

“商品/类目机会点分析”

分析思路：

- 从用户级分群继续往下钻
- 找出加购/收藏多但购买少的商品或类目
- 输出高意向未购买最多的类目 Top 20
- 解释哪些类目可能存在转化机会

这一步能让项目从“会算指标”升级为“能定位业务机会”。

## 转移到新电脑后怎么继续

1. 把整个 `taobao-user-growth-analytics` 文件夹复制到新电脑。
2. 如果不想复制 3G 原始数据，至少复制项目代码和 `data/processed/user_behavior_sample_100k.csv`，用于 MySQL 练习。
3. 如果要继续跑完整分析，必须也复制 `data/raw/UserBehavior.csv`。
4. 在新电脑安装 Python 依赖：

```bash
pip install -r requirements.txt
```

5. 如果使用 Jupyter，打开 `notebooks/03_user_segmentation.ipynb`。
6. 如果使用 MySQL，先运行 `sql/00_mysql_practice_with_sample.sql`。

## 给新 Codex 的提示词

可以把下面这段发给新电脑上的 Codex：

```text
这是一个淘宝用户行为分析作品集项目。请先阅读 docs/handoff_to_new_computer.md 和 README.md，理解当前项目进度。

当前已完成：数据质量检查、转化漏斗、用户分群、10万行 MySQL 练习样本。

请不要重新从零开始，也不要把 10万行样本当最终结论。下一步请继续做“商品/类目机会点分析”，并保持中文学习笔记风格，边做边教我。
```
