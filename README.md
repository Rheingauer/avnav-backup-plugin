# avnav-backup-plugin
A plugin for AvNav to allow backup of user data and configuration via user app.

This App will create a zipped copy of AvNav user data and configuration like tracks, routes, layouts
and installed plugins.<br>
In order to keep the size of the zip-file reasonable, chart files (.gemf, .mbtiles) and caches (mapproxy) are excluded automatically. 
For other files, the maximum file size can be set in the plugin configuration.<br>
The resulting zip-file will be stored in the user/images directory. If not to large, it can be downloaded and managed via the 
AvNav "CSS, JS, User Apps" page. Otherwise, use any sftp-client to download.
			
			
*Restore* is not part of this app. Basically you can unzip the backup file over an existing e.g. new AvNav installation 
and have exactly the configuration and data as when you created the backup. File transfer and commandline tools 
knowledge is needed, but AI will help you;-)

## License & Disclaimer
This plugin is licensed under the **MIT License** (same as [AvNav](https://github.com)) – see the [LICENSE](LICENSE) file for details.

**Disclaimer:** This software is provided "as is" without warranty of any kind. Do not rely solely on this software for navigation.
