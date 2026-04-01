import logging
import random
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ADMIN_IDS = [8318923920]

DATA_FILE = "data.json"
DAILY_BONUS = 0.4

users_db = {}
stats = {"total_generated": 0, "by_country": {}}
generated_numbers = set()
generated_emails = set()


def save_data():
    data = {
        "users": users_db,
        "stats": stats,
        "generated_numbers": list(generated_numbers),
        "generated_emails": list(generated_emails)
    }
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_data():
    global users_db, stats, generated_numbers, generated_emails
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            users_db = data.get("users", {})
            stats = data.get("stats", {"total_generated": 0, "by_country": {}})
            generated_numbers = set(data.get("generated_numbers", []))
            generated_emails = set(data.get("generated_emails", []))


load_data()

COUNTRIES = {
    "france": {"name": "🇫🇷 France", "code": "+33", "prefix": ["6", "7"], "digits": 8},
    "belgique": {"name": "🇧🇪 Belgique", "code": "+32", "prefix": ["047", "048", "049"], "digits": 6},
    "espagne": {"name": "🇪🇸 Espagne", "code": "+34", "prefix": ["6", "7"], "digits": 8},
    "suisse": {"name": "🇨🇭 Suisse", "code": "+41", "prefix": ["76", "78", "79"], "digits": 6},
    "usa": {"name": "🇺🇸 USA", "code": "+1", "prefix": ["212", "310", "646", "917"], "digits": 7, "format": "area"},
    "allemagne": {"name": "🇩🇪 Allemagne", "code": "+49", "prefix": ["15", "16", "17"], "digits": 7},
    "italie": {"name": "🇮🇹 Italie", "code": "+39", "prefix": ["3"], "digits": 9},
    "uk": {"name": "🇬🇧 UK", "code": "+44", "prefix": ["7"], "digits": 9},
    "portugal": {"name": "🇵🇹 Portugal", "code": "+351", "prefix": ["9"], "digits": 8},
    "maroc": {"name": "🇲🇦 Maroc", "code": "+212", "prefix": ["6"], "digits": 8},
    "algerie": {"name": "🇩🇿 Algerie", "code": "+213", "prefix": ["5", "6", "7"], "digits": 8},
    "tunisie": {"name": "🇹🇳 Tunisie", "code": "+216", "prefix": ["2", "5", "9"], "digits": 8},
    "canada": {"name": "🇨🇦 Canada", "code": "+1", "prefix": ["416", "514", "604", "778"], "digits": 7, "format": "area"},
    "bresil": {"name": "🇧🇷 Bresil", "code": "+55", "prefix": ["11", "21", "31"], "digits": 8},
    "mexique": {"name": "🇲🇽 Mexique", "code": "+52", "prefix": ["55", "33", "81"], "digits": 8},
}

EMAIL_DOMAINS = [
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "mail.com",
    "aol.com", "protonmail.com", "icloud.com", "live.com", "msn.com",
    "zoho.com", "yandex.com", "gmx.com", "fastmail.com", "tutanota.com"
]

FIRST_NAMES = [
    "alex", "marie", "jean", "emma", "pierre", "lea", "luc", "chloe",
    "thomas", "camille", "nicolas", "manon", "lucas", "lina", "antoine",
    "claire", "mathieu", "alice", "guillaume", "charlotte", "quentin",
    "sarah", "david", "julia", "maxime", "emilie", "alexandre", "amelie"
]

LAST_NAMES = [
    "dupont", "martin", "bernard", "dubois", "thomas", "robert", "richard",
    "petit", "durant", "moreau", "lambert", "francois", "lefevre", "louis",
    "sullivan", "durand", "bertrand", "morel", "girard", "bonnin", "guerin"
]

QUANTITIES = [
    (100, "100"),
    (500, "500"),
    (1000, "1000"),
    (2500, "2500"),
    (5000, "5000"),
    (10000, "10000"),
]

CREDITS_PER_1000 = 4
CREDITS_PER_UNIT = CREDITS_PER_1000 / 1000


def calculate_cost(quantity):
    return round(quantity * CREDITS_PER_UNIT, 2)


def generate_number(country_id):
    country = COUNTRIES[country_id]
    prefix = random.choice(country["prefix"])
    suffix = ''.join([str(random.randint(0, 9)) for _ in range(country["digits"])])
    return f"{country['code']}{prefix}{suffix}"


def generate_numbers(country_id, quantity):
    global generated_numbers
    numbers = []
    max_attempts = quantity * 10
    attempts = 0
    
    while len(numbers) < quantity and attempts < max_attempts:
        num = generate_number(country_id)
        if num not in generated_numbers and num not in numbers:
            numbers.append(num)
            generated_numbers.add(num)
        attempts += 1
    
    return numbers


def generate_email(domain=None):
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    number = random.randint(1, 999)
    
    if domain is None:
        domain = random.choice(EMAIL_DOMAINS)
    
    patterns = [
        f"{first}{last}{number}@{domain}",
        f"{first}.{last}{number}@{domain}",
        f"{first}{last}@{domain}",
        f"{first}{number}@{domain}",
        f"{first}.{last}@{domain}",
        f"{last}{first}{number}@{domain}",
    ]
    return random.choice(patterns)


def generate_emails(quantity, domain=None):
    global generated_emails
    emails = []
    max_attempts = quantity * 10
    attempts = 0
    
    while len(emails) < quantity and attempts < max_attempts:
        email = generate_email(domain)
        if email not in generated_emails and email not in emails:
            emails.append(email)
            generated_emails.add(email)
        attempts += 1
    
    return emails


def get_main_keyboard(user_id):
    keyboard = [
        [InlineKeyboardButton("📱 Generer Numeros", callback_data="menu_generate")],
        [InlineKeyboardButton("📧 Generer Emails", callback_data="menu_generate_email")],
        [InlineKeyboardButton("💰 Mon Solde", callback_data="menu_solde")],
        [InlineKeyboardButton("🎁 Bonus Quotidien", callback_data="menu_bonus")],
        [InlineKeyboardButton("💎 Tarifs", callback_data="menu_tarif")],
        [InlineKeyboardButton("📩 Contact / Recharger", url="https://t.me/tropdar")],
    ]
    if user_id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("🛠️ Admin", callback_data="menu_admin")])
    return InlineKeyboardMarkup(keyboard)


def get_country_keyboard():
    keyboard = []
    for cid, data in COUNTRIES.items():
        keyboard.append([InlineKeyboardButton(data["name"], callback_data=f"select_country_{cid}")])
    keyboard.append([InlineKeyboardButton("◀️ Retour", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def get_quantity_keyboard(country_id, user_solde, type_gen):
    keyboard = []
    for qty, label in QUANTITIES:
        cost = calculate_cost(qty)
        if user_solde >= cost:
            keyboard.append([InlineKeyboardButton(
                f"{label} ({cost} cr)", 
                callback_data=f"gen_num_{country_id}_{qty}_txt"
            )])
        else:
            keyboard.append([InlineKeyboardButton(
                f"{label} ({cost} cr) ❌", 
                callback_data=f"disabled"
            )])
    keyboard.append([InlineKeyboardButton("◀️ Retour", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def get_email_quantity_keyboard(user_solde, domain=None):
    keyboard = []
    for qty, label in QUANTITIES:
        cost = calculate_cost(qty)
        if user_solde >= cost:
            keyboard.append([InlineKeyboardButton(
                f"{label} ({cost} cr)", 
                callback_data=f"qty_email_{domain}_{qty}"
            )])
        else:
            keyboard.append([InlineKeyboardButton(
                f"{label} ({cost} cr) ❌", 
                callback_data=f"disabled"
            )])
    keyboard.append([InlineKeyboardButton("◀️ Retour", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def get_email_format_keyboard(domain, qty):
    keyboard = [
        [InlineKeyboardButton("📄 Fichier TXT", callback_data=f"gen_email_{domain}_{qty}_txt")],
        [InlineKeyboardButton("📊 Fichier CSV", callback_data=f"gen_email_{domain}_{qty}_csv")],
        [InlineKeyboardButton("◀️ Retour", callback_data="menu_generate_email")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_domain_keyboard():
    keyboard = []
    domains_per_row = 2
    for i in range(0, len(EMAIL_DOMAINS), domains_per_row):
        row = []
        for d in EMAIL_DOMAINS[i:i+domains_per_row]:
            row.append(InlineKeyboardButton(d, callback_data=f"select_domain_{d}"))
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton("🌐 Tous les domaines", callback_data="select_domain_all")])
    keyboard.append([InlineKeyboardButton("◀️ Retour", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def get_admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 Ajouter Solde", callback_data="admin_add_solde")],
        [InlineKeyboardButton("📊 Statistiques", callback_data="admin_stats")],
        [InlineKeyboardButton("👥 Utilisateurs", callback_data="admin_users")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("◀️ Retour", callback_data="back_main")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    if user_id not in users_db:
        users_db[user_id] = {
            "name": user_name,
            "joined": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "solde": 0.4,
            "generated": 0,
            "countries": [],
            "last_bonus": None
        }
        save_data()
    
    user = users_db[user_id]
    
    await update.message.reply_text(
        f"✨ *Bienvenue sur GENLIST UHQ* ✨\n\n"
        f"👤 ID: `{user_id}`\n"
        f"💰 Solde: *{user['solde']} credits*\n\n"
        f"Bienvenue {user_name}!\n\n"
        f"🚀 *TROPDAR! Depôt double tout les week end*",
        reply_markup=get_main_keyboard(user_id),
        parse_mode="Markdown"
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    
    if data == "menu_generate":
        user = users_db.get(user_id, {})
        if user.get("solde", 0) <= 0:
            await query.answer("❌ Solde insuffisant!", show_alert=True)
            return
        await query.edit_message_text(
            "📱 *Generer Numeros*\n\nSelectionnez un pays:",
            reply_markup=get_country_keyboard(),
            parse_mode="Markdown"
        )
    
    elif data == "menu_generate_email":
        user = users_db.get(user_id, {})
        if user.get("solde", 0) <= 0:
            await query.answer("❌ Solde insuffisant!", show_alert=True)
            return
        min_cost = calculate_cost(100)
        if user.get("solde", 0) < min_cost:
            await query.answer(f"❌ Minimum requis: {min_cost} credits", show_alert=True)
            return
        
        await query.edit_message_text(
            "📧 *Generer Emails*\n\n"
            f"💰 Solde: {user.get('solde', 0)} credits\n\n"
            "Selectionnez le domaine:",
            reply_markup=get_domain_keyboard(),
            parse_mode="Markdown"
        )
    
    elif data.startswith("select_domain_"):
        user = users_db.get(user_id, {})
        domain = data.replace("select_domain_", "")
        context.user_data["selected_email_domain"] = domain
        
        domain_display = domain if domain != "all" else "Tous les domaines"
        
        await query.edit_message_text(
            f"📧 Domaine: *{domain_display}*\n\n"
            f"💰 Solde: {user.get('solde', 0)} credits\n\n"
            "Selectionnez la quantite:",
            reply_markup=get_email_quantity_keyboard(user.get("solde", 0), domain),
            parse_mode="Markdown"
        )
    
    elif data.startswith("select_country_"):
        country_id = data.replace("select_country_", "")
        if country_id in COUNTRIES:
            user = users_db.get(user_id, {})
            country = COUNTRIES[country_id]
            context.user_data["selected_country"] = country_id
            
            user_solde = user.get("solde", 0)
            min_cost = calculate_cost(100)
            
            if user_solde < min_cost:
                await query.answer(f"❌ Minimum requis: {min_cost} credits", show_alert=True)
                return
            
            max_affordable = int(user_solde / CREDITS_PER_UNIT)
            
            await query.edit_message_text(
                f"📱 Pays: {country['name']}\n\n"
                f"💰 Solde: {user_solde} credits\n"
                f"📈 Max: {max_affordable} numeros\n\n"
                "Selectionnez la quantite:",
                reply_markup=get_quantity_keyboard(country_id, user_solde, "num"),
                parse_mode="Markdown"
            )
    
    elif data.startswith("qty_email_"):
        parts = data.split("_")
        if len(parts) >= 4:
            domain = parts[2]
            quantity = int(parts[3])
            
            domain_display = domain if domain != "all" else "Tous"
            
            await query.edit_message_text(
                f"📧 Selectionnez le format:\n\n"
                f"Domaine: {domain_display}\n"
                f"Quantite: {quantity}",
                reply_markup=get_email_format_keyboard(domain, quantity),
                parse_mode="Markdown"
            )
    
    elif data.startswith("gen_num_"):
        parts = data.split("_")
        if len(parts) >= 5:
            country_id = parts[2]
            quantity = int(parts[3])
            
            if country_id in COUNTRIES:
                user = users_db.get(user_id, {})
                cost = calculate_cost(quantity)
                
                if user.get("solde", 0) < cost:
                    await query.answer("❌ Solde insuffisant!", show_alert=True)
                    return
                
                country = COUNTRIES[country_id]
                numbers = generate_numbers(country_id, quantity)
                
                users_db[user_id]["solde"] -= cost
                users_db[user_id]["generated"] += quantity
                stats["total_generated"] += quantity
                stats["by_country"][country_id] = stats["by_country"].get(country_id, 0) + quantity
                if country_id not in users_db[user_id]["countries"]:
                    users_db[user_id]["countries"].append(country_id)
                save_data()
                
                keyboard = [
                    [InlineKeyboardButton("🔄 Plus", callback_data=f"select_country_{country_id}")],
                    [InlineKeyboardButton("◀️ Menu", callback_data="back_main")],
                ]
                
                await query.edit_message_text(
                    f"✅ *Termine!*\n\n"
                    f"📱 {country['name']}: *{len(numbers)}*\n"
                    f"💰 -{cost} credits\n"
                    f"💰 Solde: *{users_db[user_id]['solde']}*",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode="Markdown"
                )
                
                text_file = "\n".join(numbers)
                await query.message.reply_document(
                    document=text_file.encode(),
                    filename=f"numeros_{country_id}.txt",
                    caption=f"✅ {len(numbers)} numeros {country['name']}"
                )
    
    elif data.startswith("gen_email_"):
        parts = data.split("_")
        if len(parts) >= 5:
            domain = parts[2]
            quantity = int(parts[3])
            file_type = parts[4]
            
            user = users_db.get(user_id, {})
            cost = calculate_cost(quantity)
            
            if user.get("solde", 0) < cost:
                await query.answer("❌ Solde insuffisant!", show_alert=True)
                return
            
            email_domain = None if domain == "all" else domain
            emails = generate_emails(quantity, email_domain)
            
            users_db[user_id]["solde"] -= cost
            users_db[user_id]["generated"] += quantity
            stats["total_generated"] += quantity
            save_data()
            
            keyboard = [
                [InlineKeyboardButton("🔄 Plus Emails", callback_data="menu_generate_email")],
                [InlineKeyboardButton("◀️ Menu", callback_data="back_main")],
            ]
            
            domain_display = domain if domain != "all" else "tous domaines"
            
            await query.edit_message_text(
                f"✅ *Termine!*\n\n"
                f"📧 Emails: *{len(emails)}*\n"
                f"📄 Format: *{file_type.upper()}*\n"
                f"💰 -{cost} credits\n"
                f"💰 Solde: *{users_db[user_id]['solde']}*",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            
            if file_type == "csv":
                csv_content = "email\n" + "\n".join([f'"{e}"' for e in emails])
                await query.message.reply_document(
                    document=csv_content.encode(),
                    filename=f"emails_{domain_display}.csv",
                    caption=f"✅ {len(emails)} emails (CSV)"
                )
            else:
                text_file = "\n".join(emails)
                await query.message.reply_document(
                    document=text_file.encode(),
                    filename=f"emails_{domain_display}.txt",
                    caption=f"✅ {len(emails)} emails"
                )
    
    elif data == "disabled":
        await query.answer("❌ Solde insuffisant", show_alert=True)
    
    elif data == "menu_bonus":
        user = users_db.get(user_id, {})
        last_claim = user.get("last_bonus")
        
        if last_claim:
            last_date = datetime.strptime(last_claim, "%Y-%m-%d")
            time_diff = datetime.now() - last_date
            if time_diff < timedelta(days=1):
                next_claim = last_date + timedelta(days=1)
                remaining = next_claim - datetime.now()
                hours = remaining.seconds // 3600
                minutes = (remaining.seconds % 3600) // 60
                await query.answer(
                    f"⏰ Deja claim! Prochain dans {hours}h {minutes}m",
                    show_alert=True
                )
                return
        
        user["solde"] += DAILY_BONUS
        user["last_bonus"] = datetime.now().strftime("%Y-%m-%d")
        save_data()
        
        await query.answer(f"🎁 +{DAILY_BONUS} credits!", show_alert=True)
        await query.edit_message_text(
            f"🎉 *BONUS CLAIM!*\n\n"
            f"✅ +{DAILY_BONUS} credits!\n\n"
            f"💰 Solde: *{user['solde']}*\n\n"
            f"⏰ Revenez dans 24h!",
            reply_markup=get_main_keyboard(user_id),
            parse_mode="Markdown"
        )
    
    elif data == "menu_tarif":
        keyboard = [
            [InlineKeyboardButton("📩 Commander @tropdar", url="https://t.me/tropdar")],
            [InlineKeyboardButton("◀️ Retour", callback_data="back_main")],
        ]
        await query.edit_message_text(
            "💎 *NOS TARIFS* 💎\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "🎯 *PACK STARTER*\n"
            "💰 25 Credits\n"
            "💵 Prix: *15€*\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "⭐ *PACK PREMIUM*\n"
            "💰 40 Credits\n"
            "💵 Prix: *30€*\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "👑 *PACK VIP*\n"
            "💰 110 Credits\n"
            "💵 Prix: *50€*\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "💡 *Info:* 1000 = 4 credits",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    
    elif data == "menu_solde":
        user = users_db.get(user_id, {})
        max_nums = int(user.get("solde", 0) / CREDITS_PER_UNIT)
        await query.edit_message_text(
            f"💰 *Votre Solde*\n\n"
            f"Credits: *{user.get('solde', 0)}*\n"
            f"💡 Max: *{max_nums}* unites",
            reply_markup=get_main_keyboard(user_id),
            parse_mode="Markdown"
        )
    
    elif data == "menu_admin":
        if user_id not in ADMIN_IDS:
            await query.answer("Acces refuse", show_alert=True)
            return
        await query.edit_message_text(
            "🛠️ *Panel Admin*",
            reply_markup=get_admin_keyboard(),
            parse_mode="Markdown"
        )
    
    elif data == "back_main":
        user = users_db.get(user_id, {})
        await query.edit_message_text(
            f"✨ *Bienvenue sur GENLIST UHQ* ✨\n\n"
            f"👤 ID: `{user_id}`\n"
            f"💰 Solde: *{user.get('solde', 0)} credits*\n\n"
            f"🚀 *TROPDAR! Depôt double tout les week end*",
            reply_markup=get_main_keyboard(user_id),
            parse_mode="Markdown"
        )
    
    elif data == "admin_add_solde":
        if user_id not in ADMIN_IDS:
            return
        context.user_data["admin_state"] = "awaiting_user_id"
        await query.edit_message_text(
            "💰 *Ajouter Solde*\n\n"
            "Envoyez: `ID.solde`\n\n"
            "Exemple: `123456789.100`",
            reply_markup=get_admin_keyboard(),
            parse_mode="Markdown"
        )
    
    elif data == "admin_stats":
        if user_id not in ADMIN_IDS:
            return
        total_solde = sum(u.get("solde", 0) for u in users_db.values())
        text = f"📊 *Statistiques*\n\n"
        text += f"Total gen: *{stats['total_generated']}*\n"
        text += f"Utilisateurs: *{len(users_db)}*\n"
        text += f"Solde total: *{total_solde}*\n\n"
        text += "Top pays:\n"
        for cid, count in sorted(stats["by_country"].items(), key=lambda x: -x[1])[:5]:
            text += f"  {COUNTRIES[cid]['name']}: {count}\n"
        await query.edit_message_text(text, reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    
    elif data == "admin_users":
        if user_id not in ADMIN_IDS:
            return
        text = f"👥 *{len(users_db)} utilisateurs*\n\n"
        for uid, info in list(users_db.items())[:10]:
            text += f"• `{uid}` - {info['name']} | Solde: {info.get('solde', 0)}\n"
        await query.edit_message_text(text, reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    
    elif data == "admin_broadcast":
        if user_id not in ADMIN_IDS:
            return
        context.user_data["admin_state"] = "broadcast"
        await query.edit_message_text(
            "📢 *Broadcast*\n\nEnvoyez le message:",
            reply_markup=get_admin_keyboard(),
            parse_mode="Markdown"
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = context.user_data.get("admin_state")
    
    if state == "awaiting_user_id" and user_id in ADMIN_IDS:
        try:
            parts = update.message.text.strip().split(".")
            if len(parts) == 2:
                target_id = int(parts[0])
                amount = float(parts[1])
                
                if target_id in users_db:
                    users_db[target_id]["solde"] += amount
                    save_data()
                    await update.message.reply_text(
                        f"✅ {amount} credits ajoutes a `{target_id}`\n"
                        f"Solde: {users_db[target_id]['solde']}",
                        parse_mode="Markdown"
                    )
                else:
                    await update.message.reply_text(f"❌ Utilisateur `{target_id}` non trouve")
            else:
                await update.message.reply_text("❌ Format: `ID.solde`")
        except:
            await update.message.reply_text("❌ Erreur. Format: `ID.solde`")
        context.user_data["admin_state"] = None
    
    elif state == "broadcast" and user_id in ADMIN_IDS:
        msg = update.message.text
        context.user_data["admin_state"] = None
        sent = 0
        for uid in users_db:
            try:
                await context.bot.send_message(uid, f"📢 {msg}")
                sent += 1
            except:
                pass
        await update.message.reply_text(f"✅ Envoyé: {sent}/{len(users_db)}")


def main():
    application = Application.builder().token("8796565711:AAGwNzW31nAN3v0PFBFzQGukyFFmU8qfc4E").build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Bot demarre!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
