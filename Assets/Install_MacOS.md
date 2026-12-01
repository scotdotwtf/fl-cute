> [!WARNING]
> this has only been tested on the latest version of FL Studio (v26.1.7). older versions with older MIDI Scripting may not be compatible.

# installing on MacOS
first you have to enable a virtual MIDI device to give the script a place to run.
1. open "Audio MIDI Setup" on MacOS
2. go to Window on the Menu Bar > Show MIDI Studio and click it
3. once in the MIDI Studio window, double click on "IAC Driver" and check the box "Device is online" to enable it


after enabling the MIDI Device, you have to download and assign the script a spot in FL Studio
1. download [the latest release](https://github.com/scotdotwtf/fl-cute/releases/download/latest/Cute.zip) and drag it into your Fl Studio MIDI Scripts folder
- `Documents/Image-Line/FL Studio/Settings/Hardware/`
2. open FL Studio, click on Options in the menu panel, and go to "MIDI settings"
3. in the "MIDI options" window, click on IAC driver in the input section (lower half)
4. enable it by clicking the enable check box
5. then click the dropdown labeled "Controller type" and set it to the one labeled `☆ (ᡣ • . • ) ♡` (usually top right/last on list)

# configuring
to change the default settings cute loads with, just open the file "device_Cute.py" and change whatever settings you want the script to load with.

cute has a few commands you can run to change things on the fly by opening the Script Output window (View in the menu panel > Script Output). Run `cute.help()` to get a list of those commands:

```  
 ☆ (ᡣ • o • ) commands ♡
  
  cute.refresh()                  shuffle the colors / reapply everything
  cute.gradient(number, steps)    number = which one, steps = items per loop
  cute.solid(hex)                 solid color mode, e.g. cute.solid('#FF65BB')
  cute.rainbow(steps)             rainbow mode; steps = items per loop
  cute.offset(steps)              shift where the gradient/rainbow starts (0 = default)
  cute.priority(which)            'order' = gradient follows order of what u add, 'picker' = gradient follows order of midi and samples seperately
  cute.status()                   show what this project has saved
  cute.forget()                   back to the script's settings
  cute.help()                     show this list
```


# updating
1. [download](https://github.com/scotdotwtf/fl-cute/releases/download/latest/Cute.zip) the latest `cute_heart.py` file (in the Cute folder)
2. drag it into your Cute folder and replace the file if prompted
- `Documents/Image-Line/FL Studio/Settings/Hardware/Cute/`

<br/>

> [!NOTE]
> if you see a message in your FL Studio Console telling you that you have missing settings, then you'll have to download the latest `device_Cute.py` and replace whatever you changed!

<br/>

[←  back to main page (｡◕ . ◕｡)](../README.md)