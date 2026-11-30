![Cover Image](./Assets/Cover.png)

> [!NOTE]
> This project was made with Claude Code. I do not claim  creation of code written. All I did was find bugs and prompt for solutions. Sorry y'all. 💜

# fl-cute
 ☆ (ᡣ • . • ) ♡ 

### what is cute?
cute is a python script for FL Studio's MIDI Controller scripts. 

the main goal of it is to color your playlist to your preference, but it also has a few useful features that could speed up your workflow.

### features
- color playlist as a solid color, gradient, or rainbow
- color all tracks on the playlist
- CLI in the FL Studio "Script Output" window (so you can change colors on the fly)
- automatically route samples to the mixer (limited to inserts)

cute also remembers what colors your project uses by saving that info on track 500.

the settings you save in the file are your defaults and will show up whenever you create a project file.

# installation

> [!WARNING]
> this has only been tested on the latest version of FL Studio (v26.1.7). older versions with older MIDI Scripting may not be compatible.

### [MacOS](./Assets/Install_MacOS.md) • [Windows](./Assets/Install_Windows.md) • [Updating](./Assets/Updating.md)

# configuring
To change the default settings cute loads with, just open the file "device_Cute.py" and change whatever settings you want the script to load with.

Cute has a few commands you can run to change things on the fly by opening the Script Output window (View in the menu panel > Script Output). Run `cute.help()` to get a list of those commands:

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

# showcase
![Screenshot 1](./Assets/Screenshot%201.png) 
![Screenshot 2](./Assets/Screenshot%202.png) 
![Screenshot 3](./Assets/Screenshot%203.png) 
![Screenshot 4](./Assets/Screenshot%204.png) 
![Screenshot 5](./Assets/Screenshot%205.png) 