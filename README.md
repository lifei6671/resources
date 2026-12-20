# Loon 自用脚本集合

## 自动生成 Clash 规则

修改 `Loon/ios_rule_script/**/*.list` 并推送到 `master` 后，工作流 [Generate Clash rules](.github/workflows/clash-rules.yml) 会更新 [clash/ios_rule_script](clash/ios_rule_script)，保留子目录和文件名。也可以在 Actions 中手动运行。只有输出变化时才会自动提交。

| Loon 源文件 | Clash 订阅地址 | 建议策略 |
| --- | --- | --- |
| [AdBlock.list](Loon/ios_rule_script/AdBlock.list) | [AdBlock.yaml](https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/AdBlock.yaml) | REJECT |
| [DNS.Block.list](Loon/ios_rule_script/DNS.Block.list) | [DNS.Block.yaml](https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/DNS.Block.yaml) | REJECT |
| [Mainland.list](Loon/ios_rule_script/Mainland.list) | [Mainland.yaml](https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/Mainland.yaml) | DIRECT |
| [Overseas.list](Loon/ios_rule_script/Overseas.list) | [Overseas.yaml](https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/Overseas.yaml) | 代理 |

### 在 Clash Verge 中引用

把以下内容合并到现有配置对应的两节，按本地策略组名称调整 `🔰 IPv4代理`。拦截规则放在通用直连和代理之前，国内与海外列表放在专用服务之后、通用代理规则与最终 `MATCH` 之前。

```yaml
rule-providers:
  loon-adblock:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/AdBlock.yaml
    path: ./ruleset/loon-adblock.yaml
    interval: 3600
  loon-dns-block:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/DNS.Block.yaml
    path: ./ruleset/loon-dns-block.yaml
    interval: 3600
  loon-mainland:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/Mainland.yaml
    path: ./ruleset/loon-mainland.yaml
    interval: 3600
  loon-overseas:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/lifei6671/resources/master/clash/ios_rule_script/Overseas.yaml
    path: ./ruleset/loon-overseas.yaml
    interval: 3600

rules:
  - RULE-SET,loon-adblock,REJECT
  - RULE-SET,loon-dns-block,REJECT,no-resolve
  # 在这里保留已有的专用服务规则
  - RULE-SET,loon-mainland,DIRECT
  - RULE-SET,loon-overseas,🔰 IPv4代理
```

同一份列表的内容每小时自动刷新。新建列表时需要在客户端添加对应的 URL 和策略。清空列表会保留空规则集，删除或改名会移除旧文件，已引用的链接也需同步调整。已有的 `clash/custom-direct.yaml` 和 `clash/custom-proxy.yaml` 继续手动维护。

### 转换与检查

- 支持 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR`、`IP-CIDR6` 和 `PROCESS-NAME`。CIDR 可带 `no-resolve`，具体出口由客户端选择。
- 省略空行和整行注释，去掉域名后缀开头的点，将中文域名转为 Punycode，按首次出现顺序去重。
- `USER-AGENT` 无等价匹配方式，会在 Actions 中标出行号并跳过。其他未知规则或格式错误会停止发布，保留上次生成的文件。
- [Mihomo 的 classical YAML](https://wiki.metacubex.one/config/rule-providers/) 可以在一份列表中同时保留域名和 IP 规则。

使用 Python 3.10 或更高版本在仓库根目录运行，无需额外安装依赖。

```sh
python3 -B -m unittest discover -s scripts -p 'test_generate_clash_rules.py'
python3 scripts/generate_clash_rules.py
```
