# 🎤 Karaokê

Um karaokê que roda no seu próprio PC. Você busca a música, e ele baixa o clipe, abaixa a voz do cantor e mostra a letra acendendo palavra por palavra.

![Tela do karaokê: a letra acende palavra por palavra enquanto uma música nova entra na fila](docs/karaoke.gif)

*Demonstração com uma cantiga popular e imagens ilustrativas. O preparo da música foi acelerado.*

- **Voz a 10%**, com os instrumentos no volume normal. Dá para mudar durante a música.
- **Fila** que prepara as próximas músicas enquanto uma toca e passa sozinha para a seguinte.
- **Celular:** os convidados leem um QR code e põem músicas na fila.
- **Biblioteca:** cada música é preparada uma vez só. Depois, abre na hora.

## Instalar (só na primeira vez)

Você não precisa saber programar: é copiar e colar. Você vai precisar de:

- Um PC com Windows 10 ou 11 de 64 bits
- Uns 6 GB livres no disco, mais o espaço das músicas
- Internet boa, porque são alguns GB para baixar

### 1. Baixe o karaokê

1. [Baixe o arquivo ZIP](https://github.com/pauladis/karaoke-AI/archive/refs/heads/main.zip).
2. Clique nele com o botão direito e escolha **Extrair Tudo**.
3. Abra a pasta extraída até encontrar uma chamada `karaoke-AI-main` que tenha o arquivo `requirements.txt` dentro.
4. Mova essa pasta para o disco `C:` e mude o nome dela para `karaoke`.

No fim, o caminho deve ser `C:\karaoke`, com o `requirements.txt` logo dentro.

### 2. Instale os programas necessários

Abra o menu Iniciar, digite **PowerShell** e aperte Enter. Vai abrir uma janela de texto. Copie cada linha abaixo, cole na janela com o botão direito do mouse e aperte Enter. Espere uma terminar antes de colar a próxima e, se o Windows pedir permissão, clique em **Sim**.

```powershell
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-source-agreements --accept-package-agreements
```

Se aparecer que o programa já está instalado, tudo bem, siga em frente.

**Agora feche a janela do PowerShell e abra outra.** Sem isso, o Windows não encontra os programas novos.

### 3. Prepare o karaokê

Na janela nova, cole uma linha por vez:

```powershell
cd C:\karaoke
```

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

A última demora vários minutos e pode parecer parada. Ela terminou quando a linha `PS C:\karaoke>` aparecer de novo.

### 4. Libere a TV e os celulares (opcional)

Se for usar só o PC, pule este passo. Na mesma janela, cole a linha abaixo e clique em **Sim** quando o Windows pedir permissão:

```powershell
Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\configurar-rede.ps1`""
```

Isso libera o karaokê no firewall, só para a sua rede, e cria o endereço `localhost.karaoke` no PC.

## Ligar o karaokê

Faça isto toda vez que for usar:

1. Abra o **PowerShell** pelo menu Iniciar.
2. Cole estas linhas, uma por vez:

```powershell
cd C:\karaoke
```

```powershell
.venv\Scripts\python.exe -m app.main
```

3. Quando aparecer `Uvicorn running`, abra o navegador em **http://localhost**.

**Deixe a janela do PowerShell aberta** enquanto usa o karaokê. Para desligar, feche a janela.

Se o Windows perguntar sobre o firewall, clique em **Permitir**.

## Cantar

1. Digite o artista e a música e clique em **Buscar**.
2. Clique em **Pôr na fila** no clipe que quiser.
3. Espere a música ficar pronta. O andamento aparece na aba **Fila**.
4. Clique em **Tocar**. Daí em diante, a fila anda sozinha.

Cada música nova leva alguns minutos: uns 3 em um PC rápido, e mais em um PC simples. A primeira de todas demora mais, porque o karaokê baixa mais de 1 GB de arquivos de inteligência artificial.

### Na festa, com TV e celulares

O PC, a TV e os celulares precisam estar no mesmo Wi-Fi, e o passo 4 da instalação precisa ter sido feito.

1. No navegador da TV, abra **http://karaoke.local** e clique em **Tocar** uma vez.
2. Os convidados apontam a câmera do celular para o QR code na tela. Lá eles buscam músicas, põem na fila e, se quiserem, dizem o nome.

Deixe algumas músicas prontas antes de o pessoal chegar. Não há senha: quem abrir o endereço da TV no celular também consegue pular e apagar músicas.

### Ajustes

- **Letra adiantada ou atrasada:** mude o número em **Letra**, embaixo do clipe. Positivo atrasa, negativo adianta.
- **Letra errada ou faltando:** na aba **Biblioteca**, use **Buscar letra**, **Colar letra** ou **Trocar letra**.
- **Liberar espaço:** na **Biblioteca**, use **Apagar** em uma música ou **Limpar biblioteca** para apagar todas.

## Levar as músicas para outro PC

As músicas prontas ficam em `C:\karaoke\data`. Com o karaokê desligado, copie essa pasta para dentro da pasta `karaoke` do outro PC.

## Se algo der errado

| O que acontece | O que fazer |
| --- | --- |
| `winget` não é reconhecido | Atualize o **Instalador de Aplicativo** na Microsoft Store e abra o PowerShell de novo |
| `py` não é reconhecido | Feche o PowerShell e abra outro. Se continuar, reinicie o PC |
| Aparece `requirements.txt` e "No such file" | A pasta está no lugar errado. Confira se existe `C:\karaoke\requirements.txt` |
| O navegador não abre a página | Veja se a janela do PowerShell continua aberta e digite o endereço com `http://` |
| Erro com `address` e `port 80` ao ligar | O karaokê já está ligado em outra janela, ou outro programa está usando a porta 80 |
| A TV ou o celular não abre `karaoke.local` | Alguns aparelhos não aceitam esse nome. Use o QR code ou, na TV, o endereço de números explicado abaixo |
| As músicas não baixam mais | O YouTube deve ter mudado. Desligue o karaokê e rode o comando de atualização abaixo |

**Endereço de números:** rode `ipconfig` no PowerShell e procure **Endereço IPv4**, algo como `192.168.0.10`. Na TV, abra `http://` seguido desse número.

**Atualizar o programa que baixa as músicas:** no PowerShell, depois de `cd C:\karaoke`:

```powershell
.venv\Scripts\python.exe -m pip install -U yt-dlp
```

## Limitações

- O foco é português e inglês. Letras em japonês aparecem escritas do jeito que um brasileiro lê; outros idiomas podem sair estranhos.
- A separação da voz não é perfeita, e pode sobrar um pouco dela.
- Vídeos de mais de 15 minutos não são aceitos.

## Para quem programa

O `yt-dlp` baixa o clipe, o [Demucs](https://github.com/adefossez/demucs) separa a voz (na CPU), o [LRCLIB](https://lrclib.net) fornece as letras candidatas e o modelo `MMS_FA`, do torchaudio, alinha cada uma com a voz isolada. A que melhor combina é usada. No navegador, o áudio é o relógio, e o vídeo e a letra o seguem.

| Arquivo | Conteúdo |
| --- | --- |
| `app/main.py` | Servidor, fila e biblioteca |
| `app/pipeline.py` | Download e separação da voz |
| `app/lyrics.py` | Busca e alinhamento das letras |
| `app/japanese.py` | Letra japonesa com grafia brasileira |
| `app/static/index.html` | Tela principal (PC e TV) |
| `app/static/fila.html` | Página dos celulares |
| `data/` | Músicas e fila (fora do git) |

Com `--local` no fim do comando de ligar, só o próprio PC consegue acessar.

## Aviso legal

Para uso pessoal. Baixar vídeos do YouTube contraria os termos de serviço deles, e músicas e letras têm direitos autorais. Não distribua os arquivos que o karaokê cria.

Código sob a [licença Apache 2.0](LICENSE).
