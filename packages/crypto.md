# 認証用の乱数・ハッシュ・署名

自己ホスト開発 SDK の `@naxus/crypto` を Native の API と CLI で使います。処理には OpenSSL 3 の `libcrypto` が必要です。macOS の Homebrew では `openssl@3`、Debian ではビルド時に `libssl-dev`、実行時に `libcrypto.so.3` を用意します。通常の SDK ビルドではパッケージが使う FFI ファイルのリンク指定を解決します。

## 乱数と照合

コントローラーから呼び出すクラスの通常メソッドでも使えます。次の例はランダムな検証値から PKCE の S256 チャレンジを作ります。検証値は要求ごとに保護して保存し、ログに出さないでください。

```nx
import { AuthCrypto } from '@naxus/crypto';

class Challenge {
  create(): string {
    let auth = new AuthCrypto {};
    return auth.randomUrl(32);
  }

  s256(verifier: string): string {
    let auth = new AuthCrypto {};
    return auth.sha256Url(verifier);
  }
}
```

- `randomUrl(count)` は 1〜4095 バイトを `RAND_bytes` で取得し、パディングなしの base64url を返します。32 バイトなら 43 文字です。乱数源の失敗時は途中まで書かれた値を返さず例外にします。
- `sha256(text)` は UTF-8 の SHA-256 を小文字 64 桁の十六進で、`sha256Url(text)` は同じ 32 バイトを base64url で返します。
- `hmacSha256(key, text)` は空でない `Slice<u8>` を鍵とし、小文字 64 桁の十六進を返します。`verifyHmacSha256(key, text, tag)` は長さを確認してから `CRYPTO_memcmp` で照合します。通常の文字列比較でタグを照合する必要はありません。
- `new Base64Url {}` の `encode(bytes)`、`encodeText(text)` は最大 4095 バイトを受け取ります。`decode(value)` は `DecodedBytes` を返します。`valid` を確認し、`data.slice(0, size)` の範囲だけを使います。空文字列は成功で長さ 0 です。余分な末尾ビット、通常の base64 固有の文字、空白、パディング、長さ違反は拒否します。

生成や署名が失敗した場合は `CryptoError` の処理名で切り分けます。鍵、入力、トークン、OpenSSL の詳細を診断に含めません。乱数の作業領域は取得失敗時と変換後に消去します。渡した文字列と返り値のコピーがすべてメモリから消去される保証はありません。

## RS256

```nx
import { Rs256, RsaJwk } from '@naxus/crypto';

class Signatures {
  sign(input: string, privatePem: string): string {
    let rsa = new Rs256 { text: input };
    return rsa.sign(privatePem);
  }

  verify(input: string, key: RsaJwk, signature: string): boolean {
    let rsa = new Rs256 { text: input };
    return rsa.verifyJwk(key, signature);
  }
}
```

`input` は署名対象そのものです。JWS なら受信したヘッダーとペイロードの base64url 表現をピリオドで連結した文字列を使います。JSON の再直列化は行いません。OpenSSL の EVP に SHA-256 と RSA PKCS#1 v1.5 を明示します。RSA 鍵は 2048〜8192 ビットです。

- `sign` は暗号化されていない PKCS#8 または PKCS#1 の PEM 秘密鍵を1件受け取り、署名を base64url で返します。読み込みや署名の失敗は例外です。パスワード入力は要求しません。
- `verifyPem(publicPem, signature)` は SubjectPublicKeyInfo の `PUBLIC KEY` を1件受け取ります。PEM は最大 16384 バイトです。
- `verifyJwk(key, signature)` は選択済みの公開 JWK の `kty`、`n`、`e` を `RsaJwk` で受け取ります。`kty` は `RSA`、`n` と `e` は先頭ゼロのない符号なし整数の base64url です。指数は最大 8 バイトです。公開成分を SubjectPublicKeyInfo に格納して OpenSSL に読み込ませます。
- 鍵や署名を読み込めない場合、長さ違反、署名の不一致、検証失敗はいずれも `false` です。入力はメモリ BIO にコピーし、BIO、鍵、鍵検査と署名検証の各コンテキストを `NativeHandle` で呼び出し中だけ所有します。

信頼する発行者、鍵の取得元、`kid`、`alg`、用途、対象者や期限の確認は呼び出し側が行います。署名の一致だけで認証を完了しないでください。[連携の作業](https://github.com/naxus-lang/naxus-docs/issues/67)と [JWT の検証規則](https://github.com/naxus-lang/naxus-docs/issues/68)を参照してください。

## 再現

本体リポジトリで開発 SDK の絶対パスを `SDK` に設定します。macOS の `--listen` は空いているループバックポートで API も確認します。Linux は arm64 のカーネル、Debian 13 arm64 の sysroot、Clang と LLD、llvm-readelf、cpio、QEMU を使う隔離試験です。sysroot には busybox-static、libgcc-s1、libc6 と開発用ヘッダー、linux-libc-dev、libssl-dev、libssl3t64、zlib1g、libzstd1 を展開します。ネットワークとホストの共有ディレクトリを持たない一時 VM 内で同じ Naxus の試験を実行します。

```sh
NX_CRYPTO_PORT=54141 bash compiler/scripts/bootstrap/test-auth-crypto.sh "$SDK" --listen
bash compiler/scripts/bootstrap/fixtures/auth-crypto/linux.sh "$SDK" "$SYSROOT" "$KERNEL"
```

`--listen` は [試験用コントローラー](https://github.com/naxus-lang/naxus/blob/5f79db0997baae79fbaa9a188ede285776cc6855/compiler/scripts/bootstrap/fixtures/auth-crypto/api-controller.nx) の `GET /api/probe` を呼び、HTTP 200 と本文 `ok` を確認します。[呼び出し例](https://github.com/naxus-lang/naxus/blob/5f79db0997baae79fbaa9a188ede285776cc6855/compiler/scripts/bootstrap/fixtures/auth-crypto/check.nx)では乱数の復号、HMAC 照合、不正な公開鍵の拒否、SHA-256 の結果だけを判定し、鍵や乱数を応答に含めません。正しい公開鍵による検証と署名の試験は [既知値と異常入力の試験](https://github.com/naxus-lang/naxus/blob/5f79db0997baae79fbaa9a188ede285776cc6855/compiler/scripts/bootstrap/fixtures/auth-crypto/vectors.nx) で確認できます。

既知値は [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231.html#section-4.2)、[RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html#appendix-B)、[RFC 7515 の公開検証例](https://www.rfc-editor.org/rfc/rfc7515.html#appendix-A.2) に基づきます。署名試験の秘密鍵はプロセス内だけで生成します。試験専用の C コードで乱数失敗を再現し、OpenSSL の終了処理後に残っている割り当ての数を調べます。
