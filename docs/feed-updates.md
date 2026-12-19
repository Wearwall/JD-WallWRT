# 雅典娜上游与依赖核对记录（2026-12-19）

基线为已发布的 49436932470。固件本体继续跟随 configs/targets.conf 的分支，以下提交用于复查，不锁定后续构建。

| 固件 | 已发布提交 | 核对提交 | 内核 |
| --- | --- | --- | --- |
| LibWrt | 6686663 | [0baf5dbd](https://github.com/laipeng668/openwrt-6.x/commit/0baf5dbda5951e2b907e8245492ff1e15cfd7bb1) | 6.12.121 |
| ImmortalWrt | 71395dd | [105b8008](https://github.com/laipeng668/immortalwrt/commit/105b80088f62f14648f13194e2bfb655c4dee040) | 6.18.66 → 6.18.68（测试内核） |

ImmortalWrt 的历史有分叉，沿用上游当前分支。两个提交都保留了雅典娜设备树、网络、校准、升级和 eMMC 镜像定义。两者都已包含 OpenSSL 3.5.10、Dropbear 2026.95、BusyBox 1.37.0-r8 和 dnsmasq 2.93-r5。

以 [packages 8d87bed9](https://github.com/immortalwrt/packages/tree/8d87bed9f6714dfdafe807aedf63f0a35e36b8cc) 的 Makefile 验证。脚本在重新索引前更新下载版本和 SHA256。Docker 组件以 [Moby 的 Dockerfile](https://github.com/moby/moby/blob/docker-v29.10.2/Dockerfile) 为准，匹配 CLI、containerd、runc 和 tini。若上游整组中有更高版本，保留原组并继续使用上游依赖检查。

对未修改的 packages 目录运行以下命令即可验证脚本。测试只修改临时副本，不调用编译器。

```sh
python3 scripts/test-feed-recipes.py /path/to/openwrt/feeds/packages
```

静态验证不能证明完整固件能编译或在设备上运行。
