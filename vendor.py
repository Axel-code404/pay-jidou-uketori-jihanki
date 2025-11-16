import discord
import json
import re
import pickle
import os
import datetime
import random
from PayPaython_mobile import PayPay,PayPayError,PayPayLoginError,PayPayNetWorkError
import traceback

intents=discord.Intents.default()
client = discord.Client(intents=intents)
tree = discord.app_commands.CommandTree(client)

TOKEN = ""
datapath="" #ユーザーデータを保存するフォルダのパス
admin_list=[12345667890,1234567890] #ユーザーIDを入れてください
try:
    SETTINGS=json.load(open(f"{datapath}settings.json"))
except:
    SETTINGS={"log":"none","acc":"none","pay":"1"}
    json.dump(SETTINGS, open(f"{datapath}settings.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))

@client.event
async def on_ready():
    print(client.user)
    await tree.sync()

async def ven_autocomplete(interaction: discord.Interaction,current: str,) -> list[discord.app_commands.Choice[str]]:
    try:
        vens = pickle.load(open(f"{datapath}vendor.txt","rb"))
    except:
        vens = ["自動販売機の名前を設定できます"]
    return [discord.app_commands.Choice(name=ven, value=ven) for ven in vens if current.lower() in ven.lower()]

async def id_autocomplete(interaction: discord.Interaction,current: str,) -> list[discord.app_commands.Choice[str]]:
    try:
        id = pickle.load(open(f"{datapath}pay.txt","rb"))
    except:
        id = ["複数アカウント用の番号を設定できます"]
    return [discord.app_commands.Choice(name=oneid, value=oneid) for oneid in id if current.lower() in oneid.lower()]


@client.event
async def on_message(message:discord.Message):
    if not message.channel.guild:
        if message.author.id in admin_list:
            if message.content.startswith("!login "):
                try:
                    info=message.content.split()
                    phone=info[1]
                    password=info[2]
                    if info[3]=="x":
                        proxy=None
                    else:
                        proxy={"https":info[3],"http":info[3]}
                    if len(info)==5:
                        id=info[4]
                    else:
                        id=None
                except:
                    await message.reply("メッセージログインのフォーマットは```!login 電話番号 パスワード プロキシ (必要あれば最後にID)```です")
                    return
                try:
                    if "-" in phone:
                        phone=phone.replace("-","")
                    a=int(phone)
                    if a<100000000:
                        emb = discord.Embed(title="電話番号が間違っています！",description=f'電話番号は "08012345678" か "080-1234-5678" の形式で入力してください',color=discord.Colour.red())
                        await message.reply(embed=emb)
                        return
                except:
                    emb = discord.Embed(title="電話番号が間違っています！",description=f'電話番号は "08012345678" か "080-1234-5678" の形式で入力してください',color=discord.Colour.red())
                    await message.reply(embed=emb)
                    return
                if not info[3].startswith("http") and info[3] != "x":
                    emb = discord.Embed(title="プロキシが間違っています！",description=f'プロキシは "http(s)://ユーザー名:パスワード@IPアドレス:ポート" の形式で入力してください',color=discord.Colour.red())
                    await message.reply(embed=emb)
                    return
                await message.reply("ログインを開始します")
                try:
                    paypay=PayPay(phone,password,proxy=proxy)
                except PayPayLoginError:
                    emb = discord.Embed(title="ログインエラー",description="**電話番号 / パスワードが間違っているか、アカウントがロックされています**",color=discord.Colour.red())
                    await message.reply(embed=emb)
                    return
                except PayPayNetWorkError:
                    emb = discord.Embed(title="プロキシエラー",description=f"**日本のプロキシしか使えません！\nプロキシは http(s)://ユーザー名:パスワード@IPアドレス:ポート の形式で入力してください**",color=discord.Colour.red())
                    await message.reply(embed=emb)
                    return
                await message.reply("SMSに送信されたリンクを5分以内にここに送ってください")
                def check(message2:discord.Message):
                    return message2.channel == message.channel and message2.author.id==message.author.id
                try:
                    otu=await client.wait_for("message", check=check, timeout=300)
                except:
                    await message.reply('時間切れです')

                try:
                    paypay.login(str(otu.content))
                except Exception as e:
                    emb = discord.Embed(title="ログインエラー",description=e,color=discord.Colour.red())
                    await message.reply(embed=emb)
                    return
                
                udata={
                    "phone":phone,
                    "pass":password,
                    "duuid":paypay.device_uuid,
                    "cuuid":paypay.client_uuid,
                    "proxy":proxy,
                    "actoken":paypay.access_token,
                    "rftoken":paypay.refresh_token
                    }
                
                if id:
                    try:
                        uid=pickle.load(open(f"{datapath}pay.txt","rb"))
                        if not id in uid:
                            uid.append(id)
                    except:
                        uid=[id]
                    pickle.dump(uid, open(f"{datapath}pay.txt", 'wb'))
                
                    emb = discord.Embed(title=f"ログイン成功！ / ID：{id}",description=f"電話番号\n```{phone}```\nパスワード\n```{password}```\nプロキシ\n```{info[3]}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                    json.dump(udata, open(f"{datapath}{id}.json","w"))
                else:
                    try:
                        uid=pickle.load(open(f"{datapath}pay.txt","rb"))
                        if not "1" in uid:
                            uid.append("1")
                    except:
                        uid=["1"]
                    pickle.dump(uid, open(f"{datapath}pay.txt", 'wb'))
                    emb = discord.Embed(title="ログイン成功！",description=f"電話番号\n```{phone}```\nパスワード\n```{password}```\nプロキシ\n```{info[3]}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                    json.dump(udata, open(f"{datapath}1.json","w"))

                paypay.alive()
                await message.reply(embed=emb)

@tree.command(name="buy_button", description="購入ボタンを表示")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def buy_button(interaction: discord.Interaction,自動販売機:str,タイトル:str="購入ボタン",説明:str="ボタンを押して購入！"):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except Exception as e:
        emb = discord.Embed(title=f"この自動販売機は登録されていません\n{e}",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    emb = discord.Embed(title=タイトル,description=説明,color=discord.Colour.random())
    for item,price in vendata.items():
        emb.add_field(name=item,value=f"```{price[0]}円```",inline=False)

    
    view=discord.ui.View()
    button = discord.ui.Button(style=discord.ButtonStyle.primary, label="購入する！", custom_id=f"buy-{自動販売機}")
    button1 = discord.ui.Button(style=discord.ButtonStyle.secondary, label="在庫確認", custom_id=f"check-{自動販売機}")
    view.add_item(button)
    view.add_item(button1)
    try:
        await interaction.channel.send(view=view,embed=emb)
        await interaction.response.send_message("↓",ephemeral=True)
    except Exception as e:
        emb = discord.Embed(title=f"この自動販売機には商品がありません！\n{e}",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb,ephemeral=True)

@tree.command(name="profits", description="利益の確認")
@discord.app_commands.default_permissions(administrator=True)
async def prof(interaction: discord.Interaction):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    
    try:
        ldata=json.load(open(f"{datapath}profits.json"))
    except:
        emb = discord.Embed(title="利益ログはありません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
    emb = discord.Embed(title="利益",description=f"{ldata['pay']}円",color=discord.Colour.gold())
    await interaction.response.send_message(embed=emb, ephemeral=True)

@tree.command(name="tweak", description="Botの設定")
@discord.app_commands.default_permissions(administrator=True)
async def tweak(interaction: discord.Interaction,ログチャンネル:discord.TextChannel,実績チャンネル:discord.TextChannel=None,利益ログをクリア:bool=False):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    kotoba=""
    try:
        if ログチャンネル:
            SETTINGS["log"]=str(ログチャンネル.id)
            kotoba=kotoba+f"ログチャンネル：<#{ログチャンネル.id}>\n"
        if 実績チャンネル=="なし":
            SETTINGS["acc"]="none"
            kotoba=kotoba+"実績チャンネル：なし\n"
        elif 実績チャンネル:
            SETTINGS["acc"]=str(実績チャンネル.id)
            kotoba=kotoba+f"実績チャンネル：<#{実績チャンネル.id}>\n"
        if 利益ログをクリア:
            try:
                ldata=json.load(open(f"{datapath}profits.json"))
            except:
                emb = discord.Embed(title="利益ログはありません",description=e,color=discord.Colour.red())
                await interaction.response.send_message(embed=emb, ephemeral=True)
            ldata["pay"]="0"
            json.dump(ldata, open(f"{datapath}profits.json","w"))
            kotoba=kotoba+"利益ログをクリア\n"
        if kotoba=="":
            kotoba="変更なし！"
        json.dump(SETTINGS, open(f"{datapath}settings.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
        await interaction.response.send_message(f"**設定を変更**\n```{kotoba}```", ephemeral=True)
    except Exception as e:
        emb = discord.Embed(title="値エラー",description=e,color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)

@tree.command(name="tweak_pay", description="PayPayの設定")
@discord.app_commands.autocomplete(受け取りに使うアカウント=id_autocomplete)
@discord.app_commands.default_permissions(administrator=True)
async def tweak(interaction: discord.Interaction,受け取りに使うアカウント:str=None,受け取りランダマイズ:bool=False):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    kotoba=""
    SETTINGS=json.load(open(f"{datapath}settings.json"))
    try:
        if 受け取りランダマイズ:
            SETTINGS["pay"]="random"
            kotoba=kotoba+f"受け取りランダマイズ：True\n"
        if 受け取りに使うアカウント:
            SETTINGS["pay"]=受け取りに使うアカウント
            kotoba=kotoba+f"受け取りに使うアカウント：{受け取りに使うアカウント}\n"
        if kotoba=="":
            kotoba="変更なし！"
        json.dump(SETTINGS, open(f"{datapath}settings.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
        await interaction.response.send_message(f"**設定を変更**\n```{kotoba}```", ephemeral=True)
    except Exception as e:
        emb = discord.Embed(title="値エラー",description=e,color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)

@tree.command(name="logout", description="ユーザーデータを削除する")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(番号=id_autocomplete)
async def logout(interaction: discord.Interaction,番号:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        dataj=open(f"{datapath}{番号}.json")
        udata=json.load(dataj)
        uid=pickle.load(open(f"{datapath}pay.txt","rb"))
        uid.remove(番号)
        pickle.dump(uid, open(f"{datapath}pay.txt", 'wb'))
        ph=udata["phone"]
        pa=udata["pass"]
        uu=udata["uuid"]
        dataj.close()
    except:
        emb = discord.Embed(title="Failed...",description=f"**まずはPayPayアカウントにログインしてください！**\n{traceback.format_exc()}",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    os.rename(f'{datapath}{番号}.json', f'{datapath}{番号}-{now.year}-{now.month}-{now.day}-{now.hour}--{now.microsecond}.json')
    await interaction.response.send_message(f"ログアウトしました！\n```電話番号：{ph}\nパスワード：{pa}\nUUID：{uu}```", ephemeral=True)

@tree.command(name="create_vendor", description="自動販売機の作成")
@discord.app_commands.default_permissions(administrator=True)
async def vendor(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        ven=pickle.load(open(f"{datapath}vendor.txt","rb"))
    except:
        ven=[]
    if 自動販売機 in ven:
        emb = discord.Embed(title="この自動販売機はすでに登録されています",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    ven.append(自動販売機)
    pickle.dump(ven, open(f"{datapath}vendor.txt", 'wb'))
    json.dump({}, open(f"{datapath}{自動販売機}.json","w"))
    emb = discord.Embed(title="自動販売機を作成しました！",description=f"名前：{自動販売機}",color=discord.Colour.green())
    await interaction.response.send_message(embed=emb, ephemeral=True)

@tree.command(name="delete_vendor", description="自動販売機の削除")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def vendor(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    ven=pickle.load(open(f"{datapath}vendor.txt","rb"))
    if not 自動販売機 in ven:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    ven.remove(自動販売機)
    pickle.dump(ven, open(f"{datapath}vendor.txt", 'wb'))
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    os.rename(f"{datapath}{自動販売機}.json", f'{datapath}{自動販売機}-{now.year}-{now.month}-{now.day}-{now.hour}--{now.microsecond}.json')
    emb = discord.Embed(title="自動販売機を削除しました！",description=f"自動販売機：{自動販売機}",color=discord.Colour.green())
    await interaction.response.send_message(embed=emb, ephemeral=True)

@tree.command(name="vendor_add_item", description="自動販売機に商品を追加 / 編集")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def vendor(interaction: discord.Interaction,自動販売機:str,商品:str,値段:str,在庫に限りがあるか:bool,中身:str=None):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    if len(vendata)>24:
        emb = discord.Embed(title="この自動販売機にこれ以上商品を追加できません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    try:
        int(値段)
    except:
        emb = discord.Embed(title="値段は半角整数で入力してください",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    if 在庫に限りがあるか==True:
        if 中身:
            emb = discord.Embed(title="在庫に限りがある場合は中身を記入しないでください",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        vendata.update({商品:[値段,"0"]})
        json.dump(vendata, open(f"{datapath}{自動販売機}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
        emb = discord.Embed(title="商品を追加しました！",description=f"商品：{商品}\n値段：{値段}\n\n**Tips\n在庫に限りがある商品は /vendor_stock_items を使って在庫を補充するか、jsonファイルに直接書き込んでください**",color=discord.Colour.green())
        await interaction.response.send_message(embed=emb, ephemeral=True)
    else:
        if not 中身:
            emb = discord.Embed(title="在庫に限りがない場合は中身を記入してください",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        vendata.update({商品:[値段,"n",中身]})
        json.dump(vendata, open(f"{datapath}{自動販売機}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
        emb = discord.Embed(title="商品を追加しました！",description=f"商品：{商品}\n値段：{値段}\n中身：{中身}",color=discord.Colour.green())
        await interaction.response.send_message(embed=emb, ephemeral=True)


@tree.command(name="vendor_edit_item", description="自動販売機に商品を追加 / 編集")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def vendor(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    
    select = discord.ui.Select(placeholder="商品を選択") 
    for item,price in list(vendata.items()):
        if price[1]=="n":
            select.add_option(
                label=item,
                value=f"edit-{自動販売機}-{item}-inf",
                description=f"{price[0]}円 / {price[1]}個",
            )
        else:
            select.add_option(
                label=item,
                value=f"edit-{自動販売機}-{item}-x",
                description=f"{price[0]}円 / {price[1]}個",
            )
    view=discord.ui.View()
    view.add_item(select)
    try:
        await interaction.response.send_message(embed=discord.Embed(title="編集する商品を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
    except:
        await interaction.response.send_message(embed=discord.Embed(title="この自動販売機には商品がありません！",color=discord.Color.red()),ephemeral=True)

@tree.command(name="vendor_stock_items", description="商品に在庫を追加")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def stock_items(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    select = discord.ui.Select(placeholder="在庫に限りがある商品を選択") 
    for item,price in list(vendata.items()):
        if price[1]=="n":
            continue
        else:
            select.add_option(
                label=item,
                value=f"stock-{自動販売機}-{item}",
                description=f"{price[0]}円 / {price[1]}個",
            )
    view=discord.ui.View()
    view.add_item(select)
    try:
        await interaction.response.send_message(embed=discord.Embed(title="在庫を追加する商品を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
    except:
        await interaction.response.send_message(embed=discord.Embed(title="この自動販売機には商品がありません！",color=discord.Color.red()),ephemeral=True)

@tree.command(name="vendor_remove_items", description="商品から在庫を削除")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def remove_items(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    
    select = discord.ui.Select(placeholder="在庫に限りがある商品を選択") 
    for item,price in list(vendata.items()):
        if price[1]=="n":
            continue
        else:
            select.add_option(
                label=item,
                value=f"remove-{自動販売機}-{item}",
                description=f"{price[0]}円 / {price[1]}個",
            )
    view=discord.ui.View()
    view.add_item(select)
    try:
        await interaction.response.send_message(embed=discord.Embed(title="在庫を削除する商品を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
    except:
        await interaction.response.send_message(embed=discord.Embed(title="この自動販売機には商品がありません！",color=discord.Color.red()),ephemeral=True)

@tree.command(name="vendor_delete_item", description="自動販売機から商品を削除")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def vendor(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    
    select = discord.ui.Select(placeholder="商品を選択") 
    for item,price in list(vendata.items()):
        select.add_option(
            label=item,
            value=f"delete-{自動販売機}-{item}",
            description=f"{price[0]}円 / {price[1]}個",
        )
    view=discord.ui.View()
    view.add_item(select)
    try:
        await interaction.response.send_message(embed=discord.Embed(title="削除する商品を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
    except:
        await interaction.response.send_message(embed=discord.Embed(title="この自動販売機には商品がありません！",color=discord.Color.red()),ephemeral=True)

@tree.command(name="vendor_check", description="自動販売機に登録されてる商品を確認")
@discord.app_commands.default_permissions(administrator=True)
@discord.app_commands.autocomplete(自動販売機=ven_autocomplete)
async def vendor(interaction: discord.Interaction,自動販売機:str):
    if not interaction.guild:
        return
    if not interaction.user.id in admin_list:
        return
    try:
        vendata=json.load(open(f"{datapath}{自動販売機}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は登録されていません",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    emb = discord.Embed(title=自動販売機,color=discord.Colour.yellow())
    for item,price in vendata.items():
        if price[1]=="n":
            emb.add_field(name=item,value=f"{price[0]}円 / 在庫に限りなし",inline=False)
        else:
            emb.add_field(name=item,value=f"{price[0]}円 / 在庫{price[1]}個",inline=False)
    await interaction.response.send_message(embed=emb,ephemeral=True)

'''
#ネットワークの速度次第でインタラクションに失敗する
@tree.command(name="login", description="PayPayに登録されている電話番号/パスワードと必要ならID、使用する日本のプロキシを使ってログインする")
@discord.app_commands.autocomplete(id=id_autocomplete)
@discord.app_commands.describe(id="ログイン用のID")
async def login(interaction: discord.Interaction,電話番号:str,パスワード:str,プロキシ:str=None,id:str=None,登録済みdevice_uuid:str=None,登録済みclient_uuid:str=None):
    proxy={"https":プロキシ,"http":プロキシ}
    try:
        if "-" in 電話番号:
            電話番号=電話番号.replace("-","")
        a=int(電話番号)
        if a<100000000:
            emb = discord.Embed(title="電話番号が間違っています！",description=f'電話番号は "08012345678" か "080-1234-5678" の形式で入力してください',color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
    except:
        emb = discord.Embed(title="電話番号が間違っています！",description=f'電話番号は "08012345678" か "080-1234-5678" の形式で入力してください',color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    if not プロキシ.startswith("http") and プロキシ!=None:
        emb = discord.Embed(title="プロキシが間違っています！",description=f'プロキシは "http(s)://ユーザー名:パスワード@IPアドレス:ポート" の形式で入力してください',color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    
    if 登録済みdevice_uuid:
        await interaction.response.defer(ephemeral=True)
        try:
            if 登録済みclient_uuid:
                paypay=PayPay(電話番号,パスワード,登録済みdevice_uuid,登録済みclient_uuid,proxy=proxy)
            else:
                paypay=PayPay(電話番号,パスワード,登録済みdevice_uuid,proxy=proxy)
            udata={
                "phone":電話番号,
                "pass":パスワード,
                "duuid":paypay.device_uuid,
                "cuuid":paypay.client_uuid,
                "proxy":proxy,
                "actoken":paypay.access_token,
                "rftoken":paypay.refresh_token
                }
            if id:
                try:
                    uid=pickle.load(open(f"{datapath}{interaction.user.id}.txt","rb"))
                    if not id in uid:
                        uid.append(id)
                except:
                    uid=[id]
                pickle.dump(uid, open(f"{datapath}{interaction.user.id}.txt", 'wb'))

                emb = discord.Embed(title="ログイン成功！",description=f"電話番号\n```{電話番号}```\nパスワード\n```{パスワード}```\nプロキシ\n```{プロキシ}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                json.dump(udata, open(f"{datapath}{interaction.user.id}-{id}.json","w"))
            else:
                emb = discord.Embed(title=f"ログイン成功！ / ID：{id}",description=f"電話番号\n```{電話番号}```\nパスワード\n```{パスワード}```\nプロキシ\n```{プロキシ}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                json.dump(udata, open(f"{datapath}{interaction.user.id}.json","w"))

            await interaction.followup.send(embed=emb, ephemeral=True)

        except PayPayLoginError:
            emb = discord.Embed(title="ログインエラー",description=f"**登録されてないデバイスUUIDです**",color=discord.Colour.red())
            await interaction.followup.send(embed=emb, ephemeral=True)
            return
        except NetWorkError:
            emb = discord.Embed(title="プロキシエラー",description=f"**プロキシが使用不可です\nちゃんと接続できるか確認してください！\nプロキシは http(s)://ユーザー名:パスワード@IPアドレス:ポート の形式で入力してください**",color=discord.Colour.red())
            await interaction.followup.send(embed=emb, ephemeral=True)
            return
        except PayPayNetWorkError:
            emb = discord.Embed(title="プロキシエラー",description=f"**日本のプロキシしか使えません！\nプロキシは http(s)://ユーザー名:パスワード@IPアドレス:ポート の形式で入力してください**",color=discord.Colour.red())
            await interaction.followup.send(embed=emb, ephemeral=True)
            return
    else:
        try:
            paypay=PayPay(電話番号,パスワード,proxy=proxy)
        except PayPayLoginError:
            emb = discord.Embed(title="ログインエラー",description="**電話番号 / パスワードが間違っているか、アカウントがロックされています**",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        except NetWorkError:
            emb = discord.Embed(title="プロキシエラー",description=f"**プロキシが使用不可です\nちゃんと接続できるか確認してください！\nプロキシは http(s)://ユーザー名:パスワード@IPアドレス:ポート の形式で入力してください**",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        except PayPayNetWorkError:
            emb = discord.Embed(title="プロキシエラー",description=f"**日本のプロキシしか使えません！\nプロキシは http(s)://ユーザー名:パスワード@IPアドレス:ポート の形式で入力してください**",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        class OTU(discord.ui.Modal, title='SMSに届いたURL'):
            otu = discord.ui.TextInput(label="URL",placeholder="id=XXXXXXの6桁IDでもOK")
            async def on_submit(self, interaction: discord.Interaction):
                await interaction.response.defer(ephemeral=True)
                try:
                    paypay.login(str(self.otu))
                except Exception as e:
                    emb = discord.Embed(title="ログインエラー",description=e,color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                
                udata={
                    "phone":電話番号,
                    "pass":パスワード,
                    "duuid":paypay.device_uuid,
                    "cuuid":paypay.client_uuid,
                    "proxy":proxy,
                    "actoken":paypay.access_token,
                    "rftoken":paypay.refresh_token
                    }
                
                if id:
                    try:
                        uid=pickle.load(open(f"{datapath}{interaction.user.id}.txt","rb"))
                        if not id in uid:
                            uid.append(id)
                    except:
                        uid=[id]
                    pickle.dump(uid, open(f"{datapath}{interaction.user.id}.txt", 'wb'))
                
                    emb = discord.Embed(title="ログイン成功！",description=f"電話番号\n```{電話番号}```\nパスワード\n```{パスワード}```\nプロキシ\n```{プロキシ}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                    json.dump(udata, open(f"{datapath}{interaction.user.id}-{id}.json","w"))
                else:
                    emb = discord.Embed(title=f"ログイン成功！ / ID：{id}",description=f"電話番号\n```{電話番号}```\nパスワード\n```{パスワード}```\nプロキシ\n```{プロキシ}```\nDevice-UUID\n```{paypay.device_uuid}```\nClient-UUID\n```{paypay.client_uuid}```",color=discord.Colour.green())
                    json.dump(udata, open(f"{datapath}{interaction.user.id}.json","w"))

                await interaction.followup.send(embed=emb, ephemeral=True)

        await interaction.response.send_modal(OTU())
'''

@client.event
async def on_interaction(interaction:discord.Interaction):
    try:
        if interaction.data['component_type'] == 2:
            await on_button_click(interaction)
        if interaction.data['component_type'] == 3:
            await on_dropdown_click(interaction)
    except KeyError:
        pass
async def on_button_click(interaction: discord.Interaction):
    custom_id = interaction.data["custom_id"]
    custom_id=custom_id.split("-")
    try:
        vendata=json.load(open(f"{datapath}{custom_id[1]}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    if custom_id[0]=="buy":
        select = discord.ui.Select(placeholder="ここから選択") 
        for item,price in list(vendata.items()):
            if price[1]=="n":
                select.add_option(
                label=item,
                value=f"1-{item}-{price[0]}-{custom_id[1]}",
                description=f"{price[0]}円",
            )
            else:
                select.add_option(
                    label=item,
                    value=f"amount-{item}-{price[0]}-{custom_id[1]}",
                    description=f"{price[0]}円",
                )
        view=discord.ui.View()
        view.add_item(select)
        try:
            await interaction.response.send_message(embed=discord.Embed(title="購入する商品を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
        except:
            await interaction.response.send_message(embed=discord.Embed(title="この自動販売機には商品がないか、削除されているようです",color=discord.Color.random()),ephemeral=True)

    if custom_id[0]=="check":
        emb=discord.Embed(title="在庫",color=discord.Color.random())
        for item,amount in vendata.items():
            if amount[1]=="n":
                emb.add_field(name=item,value="在庫に限りなし",inline=False)
            else:
                emb.add_field(name=item,value=f"{amount[1]}個",inline=False)
        await interaction.response.send_message(embed=emb,ephemeral=True)

async def on_dropdown_click(interaction:discord.Interaction):
    value = interaction.data["values"][0]
    value=value.split("-")
    if value[0]=="remove":
        try:
            vendata=json.load(open(f"{datapath}{value[1]}.json"))
        except:
            emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        class Remove(discord.ui.Modal, title=f'{value[2]} から在庫を削除'):
            items = discord.ui.TextInput(label="削除する在庫",placeholder="改行で区切る\n例：\n在庫1\n在庫2\n在庫3\netc...\nなにも入力しないと在庫確認だけする",style=discord.TextStyle.long,required=False)
            async def on_submit(self, interaction: discord.Interaction):
                if not value[2] in vendata.keys():
                    emb = discord.Embed(title="この商品は削除されています",color=discord.Colour.red())
                    await interaction.response.send_message(embed=emb,ephemeral=True)
                    return
                removeitem=str(self.items).split("\n")
                itemlist=pickle.load(open(f"{datapath}{value[2]}.txt","rb"))
                if removeitem==['']:
                    allitem="\n"
                    for item in itemlist:
                        allitem=allitem+f"{item}\n"
                    await interaction.response.send_message(f"```{allitem}```",ephemeral=True)
                    return
                i=0
                ix=0
                for item in removeitem:
                    try:
                        itemlist.remove(item)
                        i=i+1
                    except:
                        ix=ix+1

                pickle.dump(itemlist, open(f"{datapath}{value[2]}.txt", 'wb'))
                vendata[value[2]][1]=int(vendata[value[2]][1])-i
                json.dump(vendata, open(f"{datapath}{value[1]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
                if ix==0:
                    emb = discord.Embed(title=f"{value[2]}から{i}個の商品を削除しました！",color=discord.Colour.green())
                else:
                    emb = discord.Embed(title=f"{value[2]}から{i}個の商品を削除しました！\n{ix}個は在庫にないため削除していません",color=discord.Colour.green())
                await interaction.response.send_message(embed=emb,ephemeral=True)

        await interaction.response.send_modal(Remove())
        return
    
    if value[0]=="stock":
        try:
            vendata=json.load(open(f"{datapath}{value[1]}.json"))
        except:
            emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        
        class Stock(discord.ui.Modal, title=f'{value[2]} に在庫を追加'):
            items = discord.ui.TextInput(label="追加する在庫",placeholder="改行で区切る\n例：\n在庫1\n在庫2\n在庫3\netc...\nなにも入力しないと在庫確認だけする",style=discord.TextStyle.long,required=False)
            async def on_submit(self, interaction: discord.Interaction):
                if not value[2] in vendata.keys():
                    emb = discord.Embed(title="この商品は削除されています",color=discord.Colour.red())
                    await interaction.response.send_message(embed=emb,ephemeral=True)
                    return
                additem=str(self.items).split("\n")
                try:
                    itemlist=pickle.load(open(f"{datapath}{value[2]}.txt","rb"))
                except:
                    itemlist=[]
                if additem==['']:
                    allitem="\n"
                    for item in itemlist:
                        allitem=allitem+f"{item}\n"
                    await interaction.response.send_message(f"```{allitem}```",ephemeral=True)
                    return
                i=0
                for item in additem:
                    if item=="":
                        continue
                    itemlist.append(item)
                    i=i+1

                pickle.dump(itemlist, open(f"{datapath}{value[2]}.txt", 'wb'))
                vendata[value[2]][1]=int(vendata[value[2]][1])+i
                json.dump(vendata, open(f"{datapath}{value[1]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
                emb = discord.Embed(title=f"{value[2]}に{i}個の商品を登録しました！",color=discord.Colour.green())
                await interaction.response.send_message(embed=emb,ephemeral=True)

        await interaction.response.send_modal(Stock())
        return
    
    if value[0]=="delete":
        try:
            vendata=json.load(open(f"{datapath}{value[1]}.json"))
        except:
            emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        if not vendata[value[2]][1]=="n":
            try:
                os.remove(f'{datapath}{value[2]}.json')
            except:
                None
        del vendata[value[2]]
        now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
        os.rename(f"{datapath}{value[2]}.txt", f'{datapath}{value[2]}-{now.year}-{now.month}-{now.day}-{now.hour}--{now.microsecond}.txt')
        json.dump(vendata, open(f"{datapath}{value[1]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
        emb = discord.Embed(title="商品を削除しました！",description=f"商品：{value[2]}",color=discord.Colour.green())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    
    if value[0]=="edit":
        try:
            vendata=json.load(open(f"{datapath}{value[1]}.json"))
        except:
            emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        class Stockinf(discord.ui.Modal, title=f'{value[2]} を編集'):
            name = discord.ui.TextInput(label="商品名",placeholder="変更なしなら入力しない",required=False)
            price = discord.ui.TextInput(label="値段",placeholder="変更なしなら入力しない",required=False)
            item = discord.ui.TextInput(label="内容",placeholder="変更なしなら入力しない",style=discord.TextStyle.long,required=False)
            async def on_submit(self, interaction: discord.Interaction):
                if not value[2] in vendata.keys():
                    emb = discord.Embed(title="この商品は削除されています",color=discord.Colour.red())
                    await interaction.response.send_message(embed=emb,ephemeral=True)
                    return
                name=str(self.name)
                price=str(self.price)
                item=str(self.item)
                maedeta=vendata[value[2]]
                kotoba=""
                if len(name)>0:
                    if len(price)>0:
                        try:
                            int(price)
                        except:
                            emb = discord.Embed(title="値段は半角整数で入力してください",color=discord.Colour.red())
                            await interaction.response.send_message(embed=emb, ephemeral=True)
                            return
                        
                        if len(item)>0:
                            vendata.update({name:[price,"n",item]})
                            del vendata[value[2]]
                            kotoba=f"{value[2]} -> {name}\n{maedeta[0]} -> {price}\n{maedeta[2]} -> {item}"
                        else:
                            vendata.update({name:[price,"n",maedeta[2]]})
                            del vendata[value[2]]
                            kotoba=f"{value[2]} -> {name}\n{maedeta[0]} -> {price}"
                    else:
                        if len(item)>0:
                            vendata.update({name:[maedeta[0],"n",item]})
                            del vendata[value[2]]
                            kotoba=f"{value[2]} -> {name}\n{maedeta[2]} -> {item}"
                        else:
                            vendata.update({name:[maedeta[0],"n",maedeta[2]]})
                            del vendata[value[2]]
                            kotoba=f"{value[2]} -> {name}"
                else:
                    if len(price)>0:
                        try:
                            int(price)
                        except:
                            emb = discord.Embed(title="値段は半角整数で入力してください",color=discord.Colour.red())
                            await interaction.response.send_message(embed=emb, ephemeral=True)
                            return
                        
                        if len(item)>0:
                            vendata[value[2]]=[price,"n",item]
                            kotoba=f"{maedeta[0]} -> {price}\n{maedeta[2]} -> {item}"
                        else:
                            vendata[value[2]]=[price,"n",maedeta[2]]
                            kotoba=f"{maedeta[0]} -> {price}"
                    else:
                        if len(item)>0:
                            vendata[value[2]]=[maedeta[0],"n",item]
                            kotoba=f"{maedeta[2]} -> {item}"
                        else:
                            emb = discord.Embed(title=f"なにも編集しませんでした...",color=discord.Colour.yellow())
                            await interaction.response.send_message(embed=emb,ephemeral=True)
                            return
                
                json.dump(vendata, open(f"{datapath}{value[1]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
                emb = discord.Embed(title=f"編集成功！",description=kotoba,color=discord.Colour.green())
                await interaction.response.send_message(embed=emb,ephemeral=True)

        class Stock(discord.ui.Modal, title=f'{value[2]} を編集'):
            name = discord.ui.TextInput(label="商品名",placeholder="変更なしなら入力しない",required=False)
            price = discord.ui.TextInput(label="値段",placeholder="変更なしなら入力しない",required=False)
            async def on_submit(self, interaction: discord.Interaction):
                if not value[2] in vendata.keys():
                    emb = discord.Embed(title="この商品は削除されています",color=discord.Colour.red())
                    await interaction.response.send_message(embed=emb,ephemeral=True)
                    return
                name=str(self.name)
                price=str(self.price)
                maedeta=vendata[value[2]]
                kotoba=""
                if len(name)>0:
                    if len(price)>0:
                        try:
                            int(price)
                        except:
                            emb = discord.Embed(title="値段は半角整数で入力してください",color=discord.Colour.red())
                            await interaction.response.send_message(embed=emb, ephemeral=True)
                            return
                        
                        vendata.update({name:[price,maedeta[1]]})
                        del vendata[value[2]]
                        kotoba=f"{value[2]} -> {name}\n{maedeta[0]} -> {price}"
                    else:
                        vendata.update({name:[maedeta[0],maedeta[1]]})
                        del vendata[value[2]]
                        kotoba=f"{value[2]} -> {name}"
                else:
                    if len(price)>0:
                        try:
                            int(price)
                        except:
                            emb = discord.Embed(title="値段は半角整数で入力してください",color=discord.Colour.red())
                            await interaction.response.send_message(embed=emb, ephemeral=True)
                            return
                        
                        vendata[value[2]]=[price,maedeta[1]]
                        kotoba=f"{maedeta[0]} -> {price}"
                    else:
                        emb = discord.Embed(title=f"なにも編集しませんでした...",color=discord.Colour.yellow())
                        await interaction.response.send_message(embed=emb,ephemeral=True)
                        return
                
                json.dump(vendata, open(f"{datapath}{value[1]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
                emb = discord.Embed(title=f"編集成功！",description=kotoba,color=discord.Colour.green())
                await interaction.response.send_message(embed=emb,ephemeral=True)

        if value[3]=="x":
            await interaction.response.send_modal(Stock())
        else:
            await interaction.response.send_modal(Stockinf())
        return

    try:
        vendata=json.load(open(f"{datapath}{value[3]}.json"))
    except:
        emb = discord.Embed(title="この自動販売機は削除されています！",color=discord.Colour.red())
        await interaction.response.send_message(embed=emb, ephemeral=True)
        return
    if value[0]=="amount":
        select = discord.ui.Select(placeholder="ここから選択")
        if int(vendata[value[1]][1])==0:
            emb = discord.Embed(title="この商品は売り切れています！",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        if int(vendata[value[1]][1])>25:
            itemnum=25
        else:
            itemnum=int(vendata[value[1]][1])
        for i in range(itemnum):
            select.add_option(
                label=f"{i+1}個",
                value=f"{i+1}-{value[1]}-{int(value[2])*int(i+1)}-{value[3]}",
                description=f"{int(value[2])*int(i+1)}円",
            )
        view=discord.ui.View()
        view.add_item(select)
        await interaction.response.send_message(embed=discord.Embed(title="購入する数を選んでください",color=discord.Color.random()), view=view,ephemeral=True)
    else:
        try:
            if SETTINGS["pay"]=="random":
                ids = pickle.load(open(f"{datapath}pay.txt","rb"))
                acid=random.choice(ids)
                udata=json.load(open(f"{datapath}{acid}.json"))
            elif "," in SETTINGS["pay"]:
                ids = SETTINGS["pay"].split(",")
                acid=random.choice(ids)
                udata=json.load(open(f"{datapath}{acid}.json"))
            else:
                acid=SETTINGS["pay"]
                udata=json.load(open(f"{datapath}{acid}.json"))
        except:
            emb = discord.Embed(title="Failed...",description=f"**ボタンを置いたユーザーのログイン情報は消滅してるようです...\n置いた人に連絡してください**\n{traceback.format_exc()}",color=discord.Colour.red())
            await interaction.response.send_message(embed=emb, ephemeral=True)
            return
        class send(discord.ui.Modal, title=f'{value[1]} を購入 ({value[2]}円)'):
            payrl = discord.ui.TextInput(label="PayPay送金リンク",placeholder="[PayPay] 受け取り依頼が届きました。下記リンクより、受け取りを完了してください。\n\nhttps://pay.paypay.ne.jp/XXXXXXXXXXXXX\n(リンクだけでも可)",style=discord.TextStyle.long)
            pasrl = discord.ui.TextInput(label="送金リンクのパスワード",placeholder="なしなら入力しない",max_length=4,min_length=4,required=False)
            async def on_submit(self, interaction: discord.Interaction):
                await interaction.response.defer()
                pattern = r"(https://pay.paypay.ne.jp/[^ ]+)"
                match = re.search(pattern, str(self.payrl))
                if match:
                    self.payrl=match.group(1)
                else:
                    emb = discord.Embed(title="Failed...",description=f"**PayPayの送金リンクが見つかりませんでした**\n\n{self.payrl}",color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                try:
                    paypay=PayPay(access_token=udata["actoken"],proxy=udata["proxy"])
                    paypay.alive()
                    link_info=paypay.link_check(self.payrl)

                except PayPayLoginError:
                    try:
                        paypay.token_refresh(udata["rftoken"])
                        udata["actoken"]=paypay.access_token
                        udata["rftoken"]=paypay.refresh_token
                        if acid:
                            json.dump(udata, open(f"{datapath}{acid}.json","w"))
                            
                        link_info=paypay.link_check(self.payrl)

                    except PayPayLoginError:
                        emb = discord.Embed(title="Failed...",description=f"**ボタンを置いたユーザーのログイン情報が無効になっています！**",color=discord.Colour.red())
                        await interaction.followup.send(embed=emb, ephemeral=True)
                        await interaction.message.delete()
                        channel=await interaction.guild.fetch_channel(int(SETTINGS["log"]))
                        emb = discord.Embed(title="運営PayPayログインエラー",description=e,color=discord.Colour.red())
                        await channel.send(embed=emb)
                        return
                    
                    except PayPayError as e:
                        emb = discord.Embed(title="Failed...",description=e,color=discord.Colour.red())
                        await interaction.followup.send(embed=emb, ephemeral=True)
                        return
            
                except PayPayError as e:
                    emb = discord.Embed(title="Failed...",description=e,color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return

                if paypay.link_status=="SUCCESS":
                    emb = discord.Embed(title="Failed...",description=f"**このリンクは受け取り済みのようです...**\n\n{self.payrl}",color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                
                elif paypay.link_status =="REJECTED":
                    emb = discord.Embed(title="Failed...",description=f"**このリンクは辞退済みのようです...**\n\n{self.payrl}",color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                
                elif paypay.link_status =="CANCELED":
                    emb = discord.Embed(title="Failed...",description=f"**このリンクはキャンセル済みのようです...**\n\n{self.payrl}",color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                
                if int(paypay.link_amount) < int(value[2]):
                    emb = discord.Embed(title="Failed...",description=f"**金額が足りません！**\n\n{self.payrl}",color=discord.Colour.red())
                    await interaction.followup.send(embed=emb, ephemeral=True)
                    return
                
                try:
                    if self.pasrl:
                        receive=paypay.link_receive(self.payrl,str(self.pasrl),link_info=link_info)

                    else:
                        if paypay.link_has_password:
                            emb = discord.Embed(title="Failed...",description=f"**このリンクにはパスワードがついています！**",color=discord.Colour.red())
                            await interaction.followup.send(embed=emb, ephemeral=True)
                            return
                        
                        receive=paypay.link_receive(self.payrl,link_info=link_info)
                except:
                    channel=await interaction.guild.fetch_channel(int(SETTINGS["log"]))
                    emb=discord.Embed(title="Half Sheetエラー",description=f"**Discord / <@{interaction.user.id}>**",color=discord.Colour.red())
                    emb.add_field(name="PayPay",value=receive)
                    try:
                        emb.set_footer(icon_url=interaction.user.avatar.url,text=f"{interaction.user.display_name} さんとの取引")
                    except:
                        emb.set_footer(text=f"{interaction.user.display_name} さんとの取引")
                    await channel.send(embed=emb)
                    return
                
                pname=paypay.link_sender_name
                if "*" in pname:
                    pname=str(pname).replace("*","＊")

                emb = discord.Embed(title="Success!",description=f"**{paypay.link_amount}円を送金しました！**\nトラブル防止のためにスクリーンショットすることを推奨します",color=discord.Colour.pink())
                try:
                    emb.set_thumbnail(url=paypay.link_sender_icon)
                except:
                    None
                try:
                    emb.set_footer(text=f"{pname} さんから\n送金ID：{paypay.link_order_id}",icon_url=interaction.user.avatar.url)
                except:
                    emb.set_footer(text=f"{pname} さんから\n送金ID：{paypay.link_order_id}")

                await interaction.followup.send(embed=emb,ephemeral=True)

                if vendata[value[1]][1]=="n":
                    emb = discord.Embed(title="商品",description=vendata[value[1]][2],color=discord.Colour.blurple())
                    syohin=f"```\n{vendata[value[1]][2]}\n```"
                else:
                    try:
                        syohin=""
                        itemlist=pickle.load(open(f"{datapath}{value[1]}.txt","rb"))
                        for i in range(int(value[0])):
                            syohin=syohin+f"```\n{itemlist[0]}\n```"
                            itemlist.remove(itemlist[0])
                    except:
                        emb = discord.Embed(title="購入エラー",description="**自動販売機には選択された個数の在庫がありませんでした\n返金についてはオーナーに連絡してください**",color=discord.Colour.red())
                        await interaction.followup.send(embed=emb,ephemeral=True)
                        channel=await interaction.guild.fetch_channel(int(SETTINGS["log"]))
                        emb=discord.Embed(title=f"購入エラー",description=f"**商品 / {value[1]} ×{value[0]}\n現在の在庫{syohin}Discord / <@{interaction.user.id}>\n[PayPay]({self.payrl})\n自動販売機には選択された個数の在庫がありませんでした**",color=discord.Colour.red())
                        try:
                            emb.set_thumbnail(url=interaction.user.avatar.url)
                            emb.set_footer(icon_url=interaction.user.avatar.url,text=f"PayPay送金ID：{paypay.link_order_id}")
                        except:
                            emb.set_footer(text=f"PayPay送金ID：{paypay.link_order_id}")
                        await channel.send(embed=emb)
                        return
                    
                    vendata[value[1]][1]=str(int(vendata[value[1]][1])-int(value[0]))
                    pickle.dump(itemlist, open(f"{datapath}{value[1]}.txt", 'wb'))
                    json.dump(vendata, open(f"{datapath}{value[3]}.json","w"), ensure_ascii=False, sort_keys=True,indent=1,separators=(',', ': '))
                    emb = discord.Embed(title="商品",description=syohin,color=discord.Colour.blurple())

                await interaction.user.send(embed=emb)

                try:
                    try:
                        ldata=json.load(open(f"{datapath}profits.json"))
                    except:
                        ldata={"pay":"0"}
                    ldata["pay"]=str(int(ldata["pay"])+int(paypay.link_amount))
                    json.dump(ldata, open(f"{datapath}profits.json","w"))

                    channel=await interaction.guild.fetch_channel(int(SETTINGS["log"]))
                    emb=discord.Embed(title=f"購入通知",description=f"**商品 / {value[1]} ×{value[0]}{syohin}Discord / <@{interaction.user.id}>\n[PayPay]({self.payrl}) / {pname}**\nPayPay受け取り合計 / {ldata['pay']}",color=discord.Colour.pink())
                    emb.set_thumbnail(url=paypay.link_sender_icon)
                    try:
                        emb.set_footer(icon_url=interaction.user.avatar.url,text=f"PayPay送金ID：{paypay.link_order_id}")
                    except:
                        emb.set_footer(text=f"PayPay送金ID：{paypay.link_order_id}")
                    await channel.send(embed=emb)
                    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
                    if not SETTINGS["acc"]=="none":
                        channel=await interaction.guild.fetch_channel(int(SETTINGS["acc"]))
                        emb=discord.Embed(title=f"実績",description=f"**ユーザー / <@{interaction.user.id}>\n商品 / {value[1]}**",color=discord.Colour.random())
                        try:
                            emb.set_thumbnail(url=interaction.user.avatar.url)
                        except:
                            None
                        emb.set_footer(text=now)
                        await channel.send(embed=emb)
                except Exception as e:
                    print(e)

        await interaction.response.send_modal(send())

client.run(TOKEN)