import datetime
import msgs
from utils import determineEmbedTweet, determineMediaToEmbed, mediaToGifConvert, clampEmbedIndex, isConvertedGifUrl
from copy import deepcopy
from numerize import numerize
import html
import re
from urllib.parse import urlencode, urlparse

def _quoteLines(match):
    # pre tag is required for Fluxer
    return "<p>" + "<br>".join("<pre>&gt;</pre> " + line for line in match.group(1).split("<br>")) + "</p>"

def _contentForFluxer(content):
    # fluxer doesn't support these ( except blockquote which is replaced with >)
    content = re.sub(r"<blockquote>(.*?)</blockquote>", _quoteLines, content, flags=re.DOTALL)
    return content.replace("<code>","<p><code>").replace("</code>","</code></p>")

def _guessImageMime(url):
    path = urlparse(url).path.lower()
    if path.endswith(".gif"):
        return "image/gif"
    if path.endswith(".png"):
        return "image/png"
    if path.endswith(".webp"):
        return "image/webp"
    if path.endswith(".avif"):
        return "image/avif"
    return "image/jpeg"

def activityToActivityPubNote(status, noteId, baseUrl, pageUrl=None):
    account = status.get("account", {})
    actorUrl = f"{baseUrl}/user.json?" + urlencode({
        "screen_name": account.get("username", ""),
        "name": account.get("display_name", ""),
        "pfp": account.get("avatar", ""),
    })
    attachments = []
    for media in status.get("media_attachments", []):
        url = media["url"]
        if media.get("type") in ("video", "gifv"):
            mediaType = "video/mp4"
        elif media.get("type") == "image":
            mediaType = _guessImageMime(url)
        else:
            continue
        attachments.append({
            "type": "Document",
            "mediaType": mediaType,
            "url": url,
        })
        # TEMPORARY: Fluxer has no thumbnail field, it uses the first other image in the post as a video's thumbnail
        # Remove if it causes issues / when it's fixed on Fluxer's end
        # See https://github.com/dylanpdx/BetterTwitFix/issues/321#issuecomment-7833178400
        # https://feedback.fluxer.com/p/5481/activitypub-video-embeds-have-no-thumbnail-on-mobile

        preview = media.get("preview_url")
        if mediaType == "video/mp4" and preview and preview != url:
            attachments.append({
                "type": "Document",
                "mediaType": _guessImageMime(preview),
                "url": preview,
            })
        ###
    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        "id": noteId,
        "type": "Note",
        "url": pageUrl or status.get("url"),
        "published": status.get("created_at"),
        "attributedTo": actorUrl,
        "to": ["https://www.w3.org/ns/activitystreams#Public"],
        "content": _contentForFluxer(status.get("content", "")),
        "attachment": attachments,
    }

def tweetDataToActivity(tweetData,embedIndex = -1):
    content=""

    likes = tweetData['likes']
    retweets = tweetData['retweets']
    likesdisp = "💖" + numerize.numerize(likes) + " 🔁" + numerize.numerize(retweets)

    if tweetData['replyingTo'] is not None:
        content += f"<blockquote>↪️ <i>Replying to @{tweetData['replyingTo']}</i></blockquote>"

    # above the text, so long posts don't cut it off
    if tweetData.get('communityNote') is not None:
        content += f"<blockquote><i>{msgs.communityNoteMarker}</i></blockquote>"

    # TODO: for long posts, maybe cap mainText to 2000 chars so the likes display can fit?
    mainText = html.escape(tweetData['text'])
    if tweetData["translation"] is not None:
        content += f"<blockquote>🌐 <i>{tweetData['translation']['source_language'].upper()}→{tweetData['translation']['destination_language'].upper()}</i></blockquote>"
        mainText=html.escape(tweetData['translation']["text"])
        
    content+=f"<p>{mainText}</p>"

    attachments=[]
    if tweetData['qrt'] is not None:
        qrtText = html.escape(tweetData['qrt']['text'])
        if "translation" in tweetData['qrt'] and tweetData['qrt']["translation"] is not None:
            qrtText = html.escape(tweetData['qrt']["translation"]["text"])
        content += f"<blockquote><b>QRT: <a href=\"{tweetData['qrtURL']}\">{tweetData['qrt']['user_screen_name']}</a></b><br>{qrtText}</blockquote>"
    if tweetData['pollData'] is not None:
        content += f"<p>{msgs.genPollDisplay(tweetData['pollData'])}</p>"
        content += "</p>"
    content += f"<code>{likesdisp}</code>\n\n"
    content = content.replace("\n","<br>")
    
    #if media is not None:
    #    attachments.append({"type":mediatype,"url":media})

    # convert date epoch to iso format
    date = tweetData['date_epoch']
    date = datetime.datetime.fromtimestamp(date).isoformat() + "Z"

    embedTweetData = determineEmbedTweet(tweetData)
    embeddingMedia = embedTweetData['hasMedia']
    allMedia = embedTweetData["media_extended"]
    #if embeddingMedia:
    #    media = determineMediaToEmbed(embedTweetData,embedIndex)
    gallery_mode = False
    embedIndex = clampEmbedIndex(embedTweetData,embedIndex)
    if embedIndex >= 0:
        allMedia = [determineMediaToEmbed(embedTweetData,embedIndex)]
    elif len(allMedia) > 0 and allMedia[0]["type"] == "video":
        allMedia = [allMedia[0]]
    else:
        galleryMedia = []
        for media in allMedia:
            if media["type"] == "image":
                galleryMedia.append(media)
            elif media["type"] == "gif":
                converted = mediaToGifConvert(deepcopy(media))
                if converted["url"] != media["url"] or isConvertedGifUrl(media["url"]):
                    galleryMedia.append(media)
        if len(galleryMedia) > 0:
            allMedia = galleryMedia
            gallery_mode = True
        elif len(allMedia) > 0:
            allMedia = [determineMediaToEmbed(embedTweetData)]

    for media in allMedia:
        if media is not None:
            media = deepcopy(media)
            if media['type'] == "gif":
                original_url = media['url']
                if  media['type'] == "gif":
                    media = mediaToGifConvert(media)
                if media['url'] == original_url and not isConvertedGifUrl(media['url']):
                    if gallery_mode:
                        continue
                    media['type'] = "gifv"
                if isConvertedGifUrl(media['url']):
                    media['type'] = "image"
                elif media['type'] == "gif":
                    media['type'] = "gifv"
            if 'thumbnail_url' not in media:
                media['thumbnail_url'] = media['url']
            if media['type'] == "image" and "?" not in media['url']:
                media['url'] += "?name=orig"
            attachments.append({
                "id": "100000000000000000",
                "type": media['type'],
                "url": media['url'],
                "preview_url": media['thumbnail_url'],
            })

    # https://docs.joinmastodon.org/methods/statuses/
    return {
	"id": tweetData['tweetID'],
	"url": f"https://x.com/{tweetData['user_screen_name']}/status/{tweetData['tweetID']}",
	"uri": f"https://x.com/{tweetData['user_screen_name']}/status/{tweetData['tweetID']}",
	"created_at": date,
	"edited_at": None,
	"reblog": None,
	"in_reply_to_account_id": None,
    "language": tweetData.get("lang", "en"),
	"content": content,
	"spoiler_text": "",
	"visibility": "public",
	"application": {
		"website": None
	},
	"media_attachments": attachments,
	"account": {
		"display_name": tweetData['user_name'],
		"username": tweetData['user_screen_name'],
		"acct": tweetData['user_screen_name'],
		"url": f"https://x.com/{tweetData['user_screen_name']}/status/{tweetData['tweetID']}",
		"uri": f"https://x.com/{tweetData['user_screen_name']}/status/{tweetData['tweetID']}",
		"locked": False,
		"avatar": tweetData['user_profile_image_url'],
		"avatar_static": tweetData['user_profile_image_url'],
		"hide_collections": False,
		"noindex": False,
	},
}