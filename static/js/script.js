

console.log("✅ RescueNow JS loaded");


setTimeout(() => {
    const flash = document.querySelector('.flashes');
    if (flash) {
        flash.style.display = 'none';
    }
}, 3000);
