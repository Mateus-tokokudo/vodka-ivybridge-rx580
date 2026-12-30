# RX 580 (Polaris) + Ivy Bridge neste fork — análise honesta

Hardware alvo: RX 580 chinesa 2048SP 8 GB (Polaris, FL 12_0, Shader Model 6.0,
sem enhanced barriers, sem mesh shaders, sem SV_Barycentrics nativo),
Xeon E5-2650 v2 sem AVX2, 20 GB de RAM.

## O que já existe neste repo

- Tradução AVX2/FMA/BMI/LZCNT/MOVBE -> AVX1 em tempo de carga
  (`apps/larp/src/ivy_bridge*.rs`, `crates/larp-loader/src/ud2_traps.rs`) e
  `vodka.exe` compilado com `target-cpu=ivybridge`. A parte de CPU está resolvida.
- É o VODKA upstream (skuza-oss/vodka v0.7.0) + esse patch. GPL-3.0.

## O bloqueio de GPU (por que não é só "adicionar barycentrics")

A criação do device em `crates/larp-gpu/src/host.rs` (`checked_device`) exige,
nesta ordem, e aborta se faltar qualquer um:

1. Shader Model 6.6 — a Polaris expõe SM 6.0.
2. D3D12 enhanced barriers (`D3D12_OPTIONS12.EnhancedBarriersSupported`),
   `ID3D12Device10` e `ID3D12GraphicsCommandList7` — a Polaris não tem
   nenhum dos três.

Ou seja: na RX 580 o VODKA morre na criação do device, antes de qualquer
shader rodar. SV_Barycentrics nem chega a ser o problema: o emissor em
`crates/larp-shader/src/emit/lower.rs` declara `SV_Barycentrics` (kind 28)
e o pull-model já retorna `Missing`, mas isso só importaria depois do device
existir.

## O que o Victory faz e por que não transplanta como código

O victory-rx580-noavx2 roda na RX 580 porque foi construído para isso:
device FL 12_0 com barreiras legadas, emulação de mesh shaders
(compute->graphics e mesh-as-vertex) e fallback de barycentrics
(`barycentrics_supported=false`: interpolação de hardware para
Interpolated/Weighted, zero para P10/P20 e leituras diretas).

Esse código vive no tradutor de shaders e no host D3D12 do Victory, com
arquitetura própria. Transplantar para o `larp-gpu`/`larp-shader` do VODKA
significaria reescrever o caminho de barreiras inteiro (o `barriers.rs` é
enhanced-barriers de ponta a ponta) e o emissor de shaders — é um fork de
meses, não um merge. Fingir o contrário seria desonesto.

## O que entrou neste PR (o viável)

- `profiles/rx580-2048sp-ivybridge.json` — perfil de settings leves
  (720p, FSR, efeitos desligados) para quando/if o caminho de GPU existir,
  e como referência do hardware alvo.
- `tools/preflight.py` — checa RAM, AVX2, presença do `vodka.exe` e da
  pasta `D3D12` (Agility SDK) e avisa claramente que Polaris é bloqueada
  pelo gate SM 6.6 + enhanced barriers, em vez de crash críptico.
- `ci/build-windows-ivybridge-rx580.yml` — workflow de build Windows
  (artifact, sem release) baseado no `release-ivybridge.yml` existente,
  incluindo esta pasta no pacote. Precisa ser movido para
  `.github/workflows/` para rodar (o app não tem permissão de workflows).

## Caminho realista

Para jogar hoje nesse hardware, o victory-rx580-noavx2 é o projeto certo
(medido: 5-6 fps nativos, texturas corretas). Este fork serve como base
de estudo do VODKA sem AVX2 e, se um dia alguém portar o caminho de
barreiras legadas + SM 6.0, o perfil e o preflight daqui já estão prontos.
