<?xml version='1.0' encoding='UTF-8'?>
<Project Type="Project" LVVersion="20008000">
	<Item Name="My Computer" Type="My Computer">
		<Property Name="server.app.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="server.control.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="server.tcp.enabled" Type="Bool">false</Property>
		<Property Name="server.tcp.port" Type="Int">0</Property>
		<Property Name="server.tcp.serviceName" Type="Str">My Computer/VI Server</Property>
		<Property Name="server.tcp.serviceName.default" Type="Str">My Computer/VI Server</Property>
		<Property Name="server.vi.callsEnabled" Type="Bool">true</Property>
		<Property Name="server.vi.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="specify.custom.address" Type="Bool">false</Property>
		<Item Name="Main.vi" Type="VI" URL="../Main.vi"/>
		<Item Name="SubVIs" Type="Folder">
			<Item Name="Physics.vi" Type="VI" URL="../Physics.vi"/>
			<Item Name="Blinker.vi" Type="VI" URL="../Blinker.vi"/>
			<Item Name="Warnings.vi" Type="VI" URL="../Warnings.vi"/>
		</Item>
		<Item Name="Typedefs" Type="Folder">
			<Item Name="Car State.ctl" Type="VI" URL="../Car State.ctl"/>
			<Item Name="States.ctl" Type="VI" URL="../States.ctl"/>
		</Item>
		<Item Name="First design" Type="Folder">
			<Item Name="dashboard.vi" Type="VI" URL="../dashboard.vi"/>
			<Item Name="Speedo.ctl" Type="VI" URL="../Speedo.ctl"/>
			<Item Name="Tach.ctl" Type="VI" URL="../Tach.ctl"/>
			<Item Name="FuelGauge.ctl" Type="VI" URL="../FuelGauge.ctl"/>
			<Item Name="TempGauge.ctl" Type="VI" URL="../TempGauge.ctl"/>
		</Item>
		<Item Name="Dependencies" Type="Dependencies"/>
		<Item Name="Build Specifications" Type="Build"/>
	</Item>
</Project>
