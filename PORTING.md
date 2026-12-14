# Notas da conversão Go → Python

Este pacote é uma conversão 1:1 do módulo Go `github.com/ontavu/onvif/v2` (e das partes de
`github.com/ontavu/go-wsd/v2` que ele importa). A estrutura de pacotes, os tipos, as
operações, a CLI e a suíte de testes foram mantidos; o que muda é o idioma.

## Correspondência de pacotes

| Go | Python |
| --- | --- |
| `xsd`, `xsd/iso8601`, `xsd/onvif` | `onvif.xsd`, `onvif.xsd.iso8601`, `onvif.xsd.onvif` |
| `device`, `media`, `ptz`, `event`, `imaging`, `analytics` | `onvif.device`, … (mesmos nomes — o nome do pacote continua a decidir o endpoint) |
| `networking` | `onvif.networking` (+ `gourl` = `net/url`, `http` = `net/http`) |
| `sdk` | `onvif.sdk` |
| `credentials` | `onvif.credentials` |
| `utils` | `onvif.utils` (sentinelas de erro) |
| `bin/onvif-cli` | `onvif.cli` (`onvif-cli` ou `python -m onvif`) |
| `bin/onvif-codegen` | `onvif.codegen` (`onvif-codegen` ou `python -m onvif.codegen`) |
| `go-wsd/gosoap`, `go-wsd/wsd` | `onvif.gosoap`, `onvif.wsd` |
| `beevik/etree`, `encoding/xml`, `encoding/json`, `zerolog`, `context` | `onvif.etree`, `onvif.goxml`, `onvif.gojson`, `onvif.zlog`, `onvif.context` |

## Decisões principais

**Tipos.** Cada `struct` Go é uma dataclass (`@struct`, só argumentos nomeados). A tag Go
fica literalmente no campo: `xf("tptz:ProfileToken")`, `xf("token,attr")`,
`xf("http://www.onvif.org/ver10/schema Password", json="-")`. Os tipos nomeados
(`type ReferenceToken xsd.String`) são `typing.NewType`, o que preserva a distinção para o
verificador de tipos e para o código (a redação de URIs procura exatamente `xsd.AnyURI`).
`*T` é `Optional[T]` (por omissão `None`), `[]T` é `list[T]`, um struct embutido é uma
classe base, e o campo `XMLName` passa a ser o atributo de classe `__xml_name__`.

**Bytes na rede.** `onvif.goxml` reimplementa as regras do `encoding/xml` (precedência do
nome do elemento, `omitempty`, `xmlns` gerado a partir da tag, prefixos de atributos,
formatação de floats do `strconv`, indentação do `MarshalIndent`) e `onvif.etree` as do
`etree` que monta o envelope. Os 715 tipos de mensagem foram serializados vazios e
preenchidos pelo Go e pelo Python e comparados byte a byte — sem diferenças. Os tipos foram
gerados mecanicamente a partir dos `types.go` (via `go/ast`), com os comentários.

**Erros.** O Go devolve `(valor, error)`; o Python levanta exceções. As cadeias de erros
mantêm-se: `errorf("%w: %w: %s", …)` constrói um `GoError` que lembra o que embrulha, e
`errors_is(err, utils.ErrNotAuthorized)` percorre a cadeia como `errors.Is`. Os `fetch_*`
continuam a não levantar nada (falhas por chamada vão para o log em trace); o `PullPoint`
continua a levantar.

**Concorrência e prazos.** Goroutines → threads (`WaitGroup.go`, mesmo padrão "um destino
por thread, sem lock"). `context.Context` mantém-se explícito como primeiro argumento
(`onvif.context`: `background`, `with_cancel`, `with_timeout`, `without_cancel`,
`after_func`); o cliente HTTP fecha o socket quando o contexto termina, por isso um prazo
interrompe mesmo uma leitura bloqueada. Durações são segundos (`float`).

**Nomes.** Operações ONVIF mantêm o nome do WSDL (`profile_s.GetProfiles(ctx, req)`,
`ptz.call_AbsoluteMove(ctx, dev, req)`); o resto segue PEP 8 (`fetch_media`, `has_ptz`,
`new_device`, `get_services`). Os campos das dataclasses mantêm os nomes Go, porque são os
nomes dos elementos XML e as chaves do JSON do `dump`.

**Métodos espalhados por ficheiros.** Em Go, `ProfileS` recebe métodos de vários ficheiros
do pacote. Em Python a classe gerada `ProfileS(ProfileSExt)` herda os métodos escritos à mão
de `sdk/profile_ext.py` (mixins de `device.py`, `media.py`, …); os `wsa_action`/`wsa_to` do
serviço de eventos são associados às classes em `event/actions.py`.

**Saída.** `onvif.gojson` segue o `encoding/json`: ordem dos campos, chaves de mapas
ordenadas, `json:"-"` omitido, lista vazia → `null` (a fatia nil do Go), floats com a
precisão do tipo declarado, `<>&` escapados. O `dump` e o `subscribe` produzem portanto o
mesmo JSON.

## Diferenças conhecidas

- A CLI usa `argparse` em vez de `cobra`: os comandos, aliases e flags são os mesmos
  (`--basedir` e `-v` em qualquer posição), mas o texto da ajuda tem outro formato.
- A listagem de interfaces usa ioctls (Linux, macOS/BSD); noutros sistemas todas as
  interfaces são tratadas como ativas e multicast, e a descoberta IPv6 só é tentada em Linux.
- O analisador XML é o `expat`: declarações de entidades são recusadas (o Go também nunca as
  expande) e a normalização de espaços em valores de atributos segue a norma XML.
- Os testes de concorrência com `-race` não têm equivalente direto; a suíte portada mantém
  os testes de comportamento concorrente (fan-out, saída não intercalada de 32 câmaras).

## Testes

`python -m pytest` corre 477 testes: os 49 ficheiros `*_test.go` convertidos, mais os
testes do parsing WS-Discovery, a verificação de que os ficheiros gerados estão atualizados
(o equivalente a `go generate && git diff --quiet`) e a verificação dos cabeçalhos de
licença (`scripts/repo-check.sh`). Nenhum teste precisa de câmara: os servidores de teste
simulam-nas, como fazia o `httptest` do Go. Os 14 testes de `tests/test_simulator.py` cobrem o
simulador (abaixo), incluindo um teste que arranca o MediaMTX incluído e publica um clip.

## Trabalhar sem Internet (adição, não existe no original Go)

Tudo o que é preciso para desenvolver e testar sem acesso à rede vem no repositório:

- `vendor/mediamtx/` — MediaMTX v1.22.1 (licença MIT) para Linux, Windows e macOS, com os
  checksums oficiais.
- `vendor/wheels/` — pytest e dependências, para `pip install --no-index --find-links
  vendor/wheels pytest .` (pytest, pluggy, iniconfig, setuptools, tomli e exceptiongroup são
  MIT; packaging, pygments e colorama são BSD/Apache; typing_extensions é PSF — todas
  permissivas). Detalhes em `vendor/README.md`.
- `onvif/simulator/` — câmaras ONVIF falsas (código nosso, MIT), com vídeo real:

      python -m onvif.simulator --cameras 4        # ou: onvif-simulator -n 4

  Arranca o MediaMTX em `rtsp://IP:8554`, publica um clip de teste por câmara em
  `rtsp://IP:8554/camN` (publicador RTSP em Python puro, sem FFmpeg), serve o ONVIF de cada
  câmara em `http://IP:8081/onvif/device_service`, 8082, … e responde ao WS-Discovery.
  Cada câmara tem perfil Media, GetStreamUri, snapshot JPEG, PTZ (absoluto, relativo,
  contínuo, presets) e eventos pull-point (`tns1:VideoSource/MotionAlarm` a cada 20 s, com
  `--motion-period`). Com `--user admin --password X` exige WS-Security como uma câmara real.
  O HLS e o WebRTC do MediaMTX ficam ligados: `http://IP:8888/cam1` num browser.

  Com o simulador a correr, `onvif-cli discover`, `onvif-cli streams`, `onvif-cli dump all
  127.0.0.1:8081` e `onvif-cli subscribe 127.0.0.1:8081` funcionam como com câmaras reais.
  As credenciais da CLI em ficheiro são indexadas pelo UUID da câmara (como no original);
  para testar a autenticação por endereço use `ONVIF_PASSWORD=X`.
- O FFmpeg não está incluído nem é necessário (LGPL/GPL). Os clipes em
  `onvif/simulator/media/` foram gerados com ele uma vez, a partir de padrões de teste
  sintéticos.
