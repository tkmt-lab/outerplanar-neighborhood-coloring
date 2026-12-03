# 外平面グラフの近傍彩色に必要な色数

Tatsuhiko Takimoto · 第 1.0.0 版 · [English](README.md)

孤立点のない外平面グラフでは、どの頂点の開近傍にも一度だけ現れる色を作るのに3色で足りる (e)。各開近傍の最大色を一度だけにするには4色で足りる (f)。後者の上界は孤立点のない木幅2以下のグラフ全体にも成り立つ。全頂点に色を付け、隣接頂点が同じ色を取ることを許す。既報の下界と合わせると、これらはそれぞれの族に必要な最小の色数になる。

clone したリポジトリのルートで次を実行すると、チェックアウト中の commit を照合できます。clone と同じ親ディレクトリに作業用ディレクトリを作り、そこに `packet.tar` と展開したファイルを保存します。

```sh
commit=$(git rev-parse --verify 'HEAD^{commit}') &&
work=$(mktemp -d ../packet-check.XXXXXXXX) &&
git archive --format=tar --output="$work/packet.tar" "$commit" &&
mkdir "$work/files" &&
tar -xf "$work/packet.tar" -C "$work/files" &&
(cd "$work/files" && python3 -B verify_manifest.py check)
```

配布 archive を入手した場合は、`packet.tar` があるディレクトリから次を実行します。空のディレクトリに展開し、`MANIFEST.json` がある場所で照合します。

```sh
unpacked=$(mktemp -d ./packet-check.XXXXXXXX) &&
tar -xf packet.tar -C "$unpacked" &&
(cd "$unpacked" && python3 -B verify_manifest.py check)
```

どちらも配布された目録を読み、成功すると `Verified 52 files.` と表示します。

[論文 PDF](paper/paper.pdf)・[検査付録](checks/README.md)・[主張一覧](paper/claims.json)・[再現手順](VERIFY.md)

## 先行研究と範囲

頂点自身も含めた閉近傍では、外平面グラフの一意最大彩色の上界3 (g) は Sedlar と Škrekovski の補題4の証明と補題5から従う。本稿はこの系の別証明を与える。三つの下界はいずれも既報である。予想9.1(c) と平面グラフ全体の値は対象外とする。

2026年11月29日時点で、Fabrici、Lužar、Rindošová、Soták（FLRS）の論文を引用する OpenAlex の63件のうち、本文を調べたのは54件。残る9件は抄録7件と書誌・断片2件までを確認した。FLRS の定義と命題番号は著者稿 v2 で照合し、掲載誌面は未読である。この範囲では (e)、(f) の上界と木幅2以下への拡張の既報を見つけられなかった。先取権は主張しない。[文献の版と確認範囲](checks/literature/remaining-editions.tsv)

## 検算と再現

上界の検算には二つの設計と三つの実装を用いた。Lean 4.35.0 が `native_decide` で検査するのは (f) の4色の固定表と小例である。任意のグラフを構成で被覆し、部品を代表で置き換える帰納は紙上で証明した。他の2表は Python で検査する。[紙上証明](checks/PROOF.md)

再現には Python 3、Latin Modern と AMS パッケージを備えた pdfLaTeX、Lean 4.35.0 付属の Lake を使う。バイト照合に用いた版は[再現手順](VERIFY.md)に記した。著者は原稿の作成と数値の検算に OpenAI Codex を含む AI の支援を用いた。本文と数学上の主張については著者が責任を負う。
