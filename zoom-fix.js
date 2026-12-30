(function(){
  var v=document.querySelector('meta[name="viewport"]');
  if(!v||/maximum-scale/i.test(v.content)||!(window.CSS&&CSS.supports&&CSS.supports('-webkit-touch-callout','none')))return;
  v.content+=', maximum-scale=1';
})();
