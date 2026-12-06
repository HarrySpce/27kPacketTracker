`terminal`
```
pip install pydivert
open 2700027220.py as admin
```

## looks for udp packets on ports 27000-27220 that contain "steamid:" or "str:"
### displays these packets and also calls bnet api to return the bungie id of the player

<b>this tool only copies packets and does not interfere with game</b><br>
unsure of an actual use for this as player id packets are only received when either of you leave the instance<br>
it seems like when your id goes out multiple times someone may be matchmaking into your instance<br>
when matchmaking it shows potential players that may appear in your lobby<br>

<b>the same scan can be done using wireshark and entering the following capture and display filters</b>

```
udp portrange 27000-27220

frame contains "steamid:" || frame contains "xbox-" || frame contains "psn-" || frame contains "egs-"
```