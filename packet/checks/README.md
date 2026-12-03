# 近傍彩色の有限表と文献集計

このディレクトリを作業場所にする。Python 3.10 以降の標準ライブラリと、`lean-toolchain` に記録した Lean 4.35.0 付属の Lake を使う。検査時のネットワーク接続と追加の Lean パッケージは不要。

## 主張文

頂点は `Fin n`、隣接は対称かつ非反射の関係である。彩色は全頂点から順序付きの `Fin k` への任意の写像で、隣接頂点も同じ色を取れる。CF は近傍内に同色の相手を持たない頂点が一つ以上あること、UM はその近傍の他の全頂点より大きい色の頂点があることを表す。添字 0 から始まる Lean の色と表の色 1,…,k は順序を保つ付け替えで対応する。

| FLRS §9 | Lean の命題（名前空間 `Neighbourhood`） | グラフ族 | 近傍・条件 | 鋭い上界 |
|---|---|---|---|---:|
| (e) | `statementE` | 孤立点なし外平面 | 開・CF | 3 |
| (f) | `statementFOuter` | 孤立点なし外平面 | 開・UM | 4 |
| (f) の拡張 | `statementFWidthTwo` | 孤立点なし木幅 2 以下 | 開・UM | 4 |
| (g) | `statementG` | 外平面、孤立点も可 | 閉・UM | 3 |

`Sharp` は「族のどのグラフにも k 色で足り、族の中に k−1 色では塗れないグラフが存在する」という量化である。外平面性は弦が交差しない円周順の存在で表し、木幅は各頂点の後続隣が高々二点のクリークをなす補完と消去順で表す。閉近傍は頂点自身を含み、孤立点でも単集合の最大色が一意になる。[主張文](Statements.lean)

## Lean で固定した検査

```sh
sha256sum -c SHA256SUMS
lake build
```

標準ターゲットは上表の四つの命題を型検査する。証明項を持つのは `OpenUM.small_checked`（3頂点の道と共有辺の並列合成）と `OpenUM.fixed_packet_checked`（所与の4色表を `Check.lean` の検査器が受理すること）である。両方に `native_decide` を使い、Lean のネイティブ評価器・コンパイラを信頼する。公理依存はコンパイル時に `#print axioms` で表示する。[検査器](Check.lean)・[有限命題](Certificate.lean)

`tables/open-um4` の gzip 表と DAG は証明書の原データで、`candidate.json` は同じデータを Lean に渡すために展開したもの。以下は固定入力を再生成してバイト比較する。

```sh
tmpdir=$(mktemp -d)
python3 -B convert.py tables/open-um4/closure.json.gz tables/open-um4/closure-dag.txt "$tmpdir/candidate.json"
cmp candidate.json "$tmpdir/candidate.json"
```

## 三つの表の再生

各ディレクトリに実現グラフ・達成行・遷移先を含む gzip JSON と、種・合成を記した DAG がある。4色表の二つの検査器は同じファイルを読む。第一の入口は各代表の直接彩色、5色表を切り詰めた負対照、11頂点の下界も検査する。`controls` に対照の元表・DAG・辺リスト・4色彩色を収録した。第二の入口はグラフの頂点順に計算した達成行を合成結果と照合し、未処理の遷移や拒否される連結終状態があれば失敗する。

```sh
python3 -B check_delivery.py tables/open-um4 controls
python3 -B verify.py tables/open-um4/closure.json.gz tables/open-um4/closure-dag.txt
python3 -B verify.py tables/open-cf3/closure.json.gz tables/open-cf3/closure-dag.txt --mode open-cf --k 3 --grammar outer
python3 -B verify.py tables/closed-um3/closure.json.gz tables/closed-um3/closure-dag.txt --mode closed-um --k 3 --grammar outer
```

| 表 | 代表 | 達成行 | 合成と種の検査 | 連結終状態の受理 |
|---|---:|---:|---:|---:|
| 開 UM、4 色 | 10 | 1,487 | 201 | 9/9 |
| 開 CF、3 色 | 13 | 507 | 308 | 9/9 |
| 閉 UM、3 色 | 68 | 2,345 | 9,218 | 64/64 |

開 CF の下界例は三角形で、どの頂点でも二つの隣が異色でなければならない。開 UM の 11 頂点の例は上の第一の入口で 3 色の全割当てを調べる。閉 UM の下界例は 5 サイクルである。2 色で塗れると各閉近傍に高い色がちょうど一つ必要になる。高い色の頂点数を h とすると、各頂点が三つの閉近傍に属すため 3h = 5 となり矛盾する。

一般のグラフへの段は紙上の帰納による。連結成分を二端子の式に分解し、実辺と連結性が一致する代表を選ぶ。代表で受理した外部条件が元の部品でも通るという包含を、端子色を固定して各子に適用する。根で外部信号を空にして成分の彩色を得る。外平面の3色表では非交差円周順を三角形分割し、根の弦で区間に分ける。分割用に補った弦を近傍へ加えるのは元のグラフにその辺がある場合だけである。Lean の一般命題はこの構文の被覆と置換の帰納を定式化・証明する段まで進んでいない。4色の分解と置換の詳細は同梱の紙上証明にある。[紙上証明](PROOF.md)

## 文献の版と集計

```sh
python3 -B recount.py
python3 -B regression.py
```

`literature/population.tsv` は FLRS の OpenAlex 被引用スナップショットの ID と当初の本文取得区分である。`original.tsv` は元の88版行、`update.tsv` は18版行の追補。追補を ID と旧版の組で結合する。対応する取得記録（`*-routes.jsonl`）をキーで引き、各読了行を ID・版・URL・PDF の取得と SHA256 で照合する。元台帳にはハッシュ列がないため、`pdf-editions.tsv` に元台帳の版と取得記録のハッシュの固定対応を添えた。追補では台帳のハッシュも照合する。`coauthor-query.json` は S–Š の共著者検索結果の版を再照合する入力である。保存済みの取得証拠を使い、PDF 本体の再取得は行わない。追補の既読 PDF を手元に持つ場合は `--pdf-dir` でファイルのバイト列も照合できる。

出力は実際の既読54 ID とその補集合の未読9 ID、交差・重複・和集合の各件数を含む。FLRS の著者稿 v2 と掲載誌面は別の版として台帳にあり、掲載誌面は被引用63件の外で本文未読である。後続の対象版・所在・読めた範囲は [残る版の一覧](literature/remaining-editions.tsv) にある。2026-11-29 時点で未読9件（書誌・断片2、抄録7）と掲載誌面が残った。集計は先行結果の有無を確定しない。

`regression.py` は一時コピーで本文状態・版・ハッシュ・ID を変更し、文献集計の終了値を確認する。4色表では先頭行の各列を順に JSON の true と false に替え、同じ入力を両方のコマンドに渡して各終了値を表示する。
