import os
from itertools import cycle
from types import SimpleNamespace

import twExtract
import utils
from vx_testdata import *
import twitfix

def test_twextract_syndicationAPI():
    tweet = twExtract.extractStatus_syndication(testMediaTweet,workaroundTokens=tokens)
    assert utils.stripEndTCO(utils.stripEndTCO(tweet["full_text"]))==testMediaTweet_compare['text']

def test_twextract_extractStatusV2Rest():
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULT_BY_REST_ID,testTextTweet,None)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testTextTweet_compare['text']
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULT_BY_REST_ID,testVideoTweet,None)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testVideoTweet_compare['text']
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULT_BY_REST_ID,testMediaTweet,None)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULT_BY_REST_ID,testMultiMediaTweet,None)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])[:94]==testMultiMediaTweet_compare['text'][:94]
    

def test_twextract_v2API_Anon():
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULT_BY_REST_ID_ANON,testMediaTweet,workaroundTokens=tokens)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']

def test_twextract_v2API():
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULTS_BY_IDS,testMediaTweet,workaroundTokens=tokens)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']

def test_twextract_v2AndroidAPI():
    tweet = twExtract.extractStatusGraphql(twExtract.CONVERSATION_TIMELINE_V2,testMediaTweet,workaroundTokens=tokens)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']

def test_twextract_v2iOSAPI():
    tweet = twExtract.extractStatusGraphql(twExtract.CONVERSATION_TIMELINE,"https://twitter.com/i/status/2118545187425173643",workaroundTokens=tokens)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']

def test_twextract_extractStatusV2TweetDetails():
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_DETAIL,testMediaTweet,workaroundTokens=tokens)['legacy']
    assert utils.stripEndTCO(tweet["full_text"])==testMediaTweet_compare['text']

## Tweet retrieve tests ##
    
def test_twextract_extractV2():
    tweet = twExtract.extractStatusGraphql(twExtract.TWEET_RESULTS_BY_IDS,testTextTweet,workaroundTokens=tokens)

def test_twextract_UserExtract():
    rawUserData = twExtract.extractUser(testUser,workaroundTokens=tokens)
    user = twitfix.getApiUserResponse(rawUserData)
    assert user["screen_name"]=="jack"
    assert user["id"]==12
    assert user["created_at"] == "Tue Mar 21 20:50:14 +0000 2006"

def test_twextract_UserExtractID():
    rawUserData = twExtract.extractUser(testUserIDUrl,workaroundTokens=tokens)
    user = twitfix.getApiUserResponse(rawUserData)
    assert user["screen_name"]=="jack"
    assert user["id"]==12
    assert user["created_at"] == "Tue Mar 21 20:50:14 +0000 2006"

def test_twextract_UserExtractWeirdURLs():
    for url in testUserWeirdURLs:
        rawUserData = twExtract.extractUser(url,workaroundTokens=tokens)
        user = twitfix.getApiUserResponse(rawUserData)
        assert user["screen_name"]=="jack"
        assert user["id"]==12
        assert user["created_at"] == "Tue Mar 21 20:50:14 +0000 2006"

def test_twextract_videoTweetExtract():
    tweet = twExtract.extractStatus(testVideoTweet,workaroundTokens=tokens)
    assert utils.stripEndTCO(tweet["legacy"]["full_text"])==testVideoTweet_compare['text']
    assert 'extended_entities' in tweet
    assert len(tweet['extended_entities']["media"])==1
    video = tweet['extended_entities']["media"][0]
    assert video["media_url_https"]==testVideoTweet_compare['media_extended'][0]['thumbnail_url']
    assert video["type"]=="video"
    

def test_twextract_mediaTweetExtract():
    tweet = twExtract.extractStatus(testMediaTweet,workaroundTokens=tokens)
    assert utils.stripEndTCO(tweet['legacy']["full_text"])==testMediaTweet_compare['text']
    assert 'extended_entities' in tweet
    assert len(tweet['extended_entities']["media"])==1
    video = tweet['extended_entities']["media"][0]
    
    assert video["media_url_https"]==testMediaTweet_compare['media_extended'][0]['thumbnail_url']
    assert video["type"]=="photo"
    

def test_twextract_multimediaTweetExtract():
    tweet = twExtract.extractStatus(testMultiMediaTweet,workaroundTokens=tokens)
    assert utils.stripEndTCO(tweet['legacy']["full_text"])[:94]==testMultiMediaTweet_compare['text'][:94]
    assert 'extended_entities' in tweet
    assert len(tweet['extended_entities']["media"])==3
    video = tweet['extended_entities']["media"][0]
    assert video["media_url_https"]==testMultiMediaTweet_compare["mediaURLs"][0]
    assert video["type"]=="photo"
    video = tweet['extended_entities']["media"][1]
    assert video["media_url_https"]==testMultiMediaTweet_compare["mediaURLs"][1]
    assert video["type"]=="photo"

def test_twextract_pollTweetExtract(): # basic check if poll data exists
    tweet = twExtract.extractStatus("https://twitter.com/norm/status/651169346518056960",workaroundTokens=tokens)
    assert 'card' in tweet
    assert tweet['card']['name']=="poll2choice_text_only"

def test_twextract_NSFW_TweetExtract():
    tweet = twExtract.extractStatus(testNSFWTweet,workaroundTokens=tokens) # For now just test that there's no error

def test_twextract_feed():
    tweets = twExtract.extractUserFeedFromId(testUserID,workaroundTokens=tokens) # For now just test that there's no error
    assert len(tweets)>0

def _mockUsers(monkeypatch, *users):
    responses = cycle([{"data": {key: {"result": user} for key in ["user", "users", "user_result"]}} for user in users])
    monkeypatch.setattr(twExtract, "_graphqlGet", lambda *args: SimpleNamespace(status_code=200, headers={}, json=lambda: next(responses)))

ageRestricted = {"__typename": "UserUnavailable", "message": "User is age-restricted"}

def test_twextract_ageRestrictedTriesOtherTokens(monkeypatch):
    user = {"__typename": "User"}
    _mockUsers(monkeypatch, ageRestricted, user)
    assert twExtract.extractUser(testUser, ["a", "b"])["data"]["user"]["result"] == user

def test_failedUserEmbedLinksToProfile(monkeypatch):
    _mockUsers(monkeypatch, ageRestricted, None)
    monkeypatch.setitem(twitfix.config["config"], "workaroundTokens", "a,b")
    html = twitfix.app.test_client().get("/jack").get_data(as_text=True)
    assert "User is age-restricted" in html
    assert '<meta content="https://twitter.com/jack" property="og:url" />' in html
