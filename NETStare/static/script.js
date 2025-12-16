function openTab(tabId){
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(t => t.classList.remove('active'));

    document.getElementById(tabId).classList.add('active');

    const btn = document.getElementById('btn_' + tabId);
    if (btn) btn.classList.add('active');
}

window.onload = function(){
    let active = window.active_tab_value || "whoami_tab";
    openTab(active);
};

let evtSource = null;
let pingSource = null;

function startPing(event) {
    event.preventDefault();

    let target = document.getElementById("ping_target_rt").value.trim();
    if (!target) return;

    if (pingSource) pingSource.close();

    document.getElementById("ping_rt_body").innerHTML = "";

    pingSource = new EventSource(`/ping_stream?target=${target}&count=5`);

    pingSource.onmessage = function(event) {
        let res = JSON.parse(event.data);
        let row = `
          <tr>
            <td>${res.seq}</td>
            <td>${res.ip}</td>
            <td>${res.time}</td>
            <td>${res.ttl}</td>
            <td>${res.status}</td>
          </tr>`;
        document.getElementById("ping_rt_body").innerHTML += row;

        if (res.seq >= 5) pingSource.close();
    };
}

function toggleScan() {
    fetch("/scan_wifi_toggle", { method: "POST" })
    .then(res => res.json())
    .then(data => {
      if (data.status === "started") startStream();
      else stopStream();
    });
}

function startStream() {
    evtSource = new EventSource("/wifi_stream");

    evtSource.onmessage = function(event) {
        let data = JSON.parse(event.data);
        let tbody = document.querySelector("#wifi_table tbody");
        tbody.innerHTML = "";

        data.forEach(wifi => {
            let row = `
              <tr>
                <td>${wifi.ssid}</td>
                <td>${wifi.signal}</td>
                <td>${wifi.bssid}</td>
                <td>${wifi.vendor}</td>
                <td>${wifi.channel}</td>
                <td>${wifi.band}</td>
                <td>${wifi.security}</td>
              </tr>`;
            tbody.innerHTML += row;
        });
    };
}

function stopStream() {
    if (evtSource) evtSource.close();
    evtSource = null;
    document.querySelector("#wifi_table tbody").innerHTML = "";
}
