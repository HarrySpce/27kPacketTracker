import ctypes
import json
import os
import re
import sys
import urllib.request
from datetime import datetime

import pydivert

apiKey = "32863bbb9d754efeb3c885f3d3e43682"		# d2 api key

portFilter = ("udp and ((udp.SrcPort >= 27000 and udp.SrcPort <= 27220) or " "(udp.DstPort >= 27000 and udp.DstPort <= 27220))")

# "steamid:" + 17 digits or "str:" + ID (str:xbox-4000...)
idPattern = re.compile(rb"steamid:\d{17}|str:[A-Za-z0-9_\-]+")
platformPattern = re.compile(r"^str:(xbox|psn|egs)-([0-9A-Fa-f]{16})$")
membershipTypes = {"xbox": 1, "psn": 2, "egs": 6}

green = "\033[92m"
red = "\033[91m"
reset = "\033[0m"

nameCache = {}	# stores ids to reduce api calls

def apiGet(apiPath):
    request = urllib.request.Request("https://www.bungie.net/Platform" + apiPath, headers={"X-API-Key": apiKey})
    with urllib.request.urlopen(request, timeout=10) as response:
        responseData = json.load(response)
    if responseData.get("ErrorCode") != 1:
        raise RuntimeError(responseData.get("Message", "API error"))
    return responseData["Response"]

def lookupName(playerId):
    if playerId.startswith("steamid:"):
        steamLink = apiGet(f"/User/GetMembershipFromHardLinkedCredential/SteamId/{playerId[8:]}/")
        membershipId, membershipType = steamLink["membershipId"], steamLink["membershipType"]
    else:
        platformMatch = platformPattern.match(playerId)
        if not platformMatch:
            return "(unknown platform)"
        membershipId, membershipType = int(platformMatch.group(2), 16), membershipTypes[platformMatch.group(1)]

    profile = apiGet(f"/User/GetMembershipsById/{membershipId}/{membershipType}/")
    for membership in profile.get("destinyMemberships", []):
        if membership.get("bungieGlobalDisplayName"):
            return f"{membership['bungieGlobalDisplayName']}#{membership['bungieGlobalDisplayNameCode']:04d}"
    return "(no Bungie name found)"

def getName(playerId):
    if playerId not in nameCache:
        try:
            nameCache[playerId] = lookupName(playerId)
        except Exception as error:
            return f"(lookup failed: {error})"
    return nameCache[playerId]

def main():
    if not ctypes.windll.shell32.IsUserAnAdmin():	# ask to reopen as admin, then close this copy
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{os.path.abspath(sys.argv[0])}"', None, 1)
        return

    os.system("")	# enable colour codes in the console
    ctypes.windll.kernel32.SetConsoleTitleW("27000-27220 player id tracker")

    # only copies packets
    with pydivert.WinDivert(portFilter, flags=pydivert.Flag.SNIFF) as search:
        print("listening...")
        for packet in search:
            playerIds = dict.fromkeys(foundId.decode() for foundId in idPattern.findall(packet.payload or b""))
            if not playerIds:
                continue
            timestamp = datetime.now().strftime("%H:%M:%S")
            if packet.is_outbound:
                direction, remoteAddress = f"{red}OUT{reset}", f"{packet.dst_addr}:{packet.dst_port}"
            else:
                direction, remoteAddress = f"{green}IN {reset}", f"{packet.src_addr}:{packet.src_port}"
            for playerId in playerIds:
                print(f"[{timestamp}] {direction} {playerId}  ({remoteAddress})")
                print(f"           -> {getName(playerId)}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as error:
        print(f"\nError: {error}")
        input("Press Enter to close...")