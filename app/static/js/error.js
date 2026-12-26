const back = document.getElementById('back');
if (back && history.length > 1) { back.hidden = false; back.onclick = () => history.back(); }
